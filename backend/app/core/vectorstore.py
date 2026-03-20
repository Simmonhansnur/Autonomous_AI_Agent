"""
ChromaDB vector store manager.

Provides lifecycle hooks for the ChromaDB persistent client and helper
functions for adding, querying, and deleting document embeddings.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# ── Module-level state ────────────────────────────────
_chroma_client: Optional[chromadb.ClientAPI] = None


def init_vectorstore() -> None:
    """Initialise the ChromaDB persistent client. Called at app startup."""
    global _chroma_client

    settings = get_settings()
    logger.info("Initialising ChromaDB at %s …", settings.CHROMA_PERSIST_DIR)

    _chroma_client = chromadb.PersistentClient(
        path=settings.CHROMA_PERSIST_DIR,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    logger.info("✅ ChromaDB initialised.")


def get_chroma_client() -> chromadb.ClientAPI:
    """Return the active ChromaDB client."""
    if _chroma_client is None:
        raise RuntimeError(
            "ChromaDB is not initialised. "
            "Ensure init_vectorstore() was called during app startup."
        )
    return _chroma_client


def get_or_create_collection(collection_name: str) -> chromadb.Collection:
    """Get or create a ChromaDB collection by name."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def add_documents_to_collection(
    collection_name: str,
    ids: List[str],
    documents: List[str],
    embeddings: List[List[float]],
    metadatas: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """
    Add document chunks with pre-computed embeddings to a collection.
    """
    collection = get_or_create_collection(collection_name)
    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    logger.info(
        "Added %d chunks to collection '%s'.",
        len(ids),
        collection_name,
    )


def query_collection(
    collection_name: str,
    query_embedding: List[float],
    n_results: int = 5,
    where: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Query a ChromaDB collection with a pre-computed embedding vector.

    Returns raw ChromaDB query results dict with keys:
    ids, documents, distances, metadatas.
    """
    client = get_chroma_client()

    try:
        collection = client.get_collection(name=collection_name)
    except Exception:
        logger.warning("Collection '%s' not found.", collection_name)
        return {"ids": [[]], "documents": [[]], "distances": [[]], "metadatas": [[]]}

    query_params: Dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": n_results,
    }
    if where:
        query_params["where"] = where

    return collection.query(**query_params)


def delete_from_collection(
    collection_name: str,
    where: Dict[str, Any],
) -> None:
    """Delete documents from a collection matching *where* filter."""
    client = get_chroma_client()

    try:
        collection = client.get_collection(name=collection_name)
        collection.delete(where=where)
        logger.info(
            "Deleted chunks from collection '%s' with filter %s.",
            collection_name,
            where,
        )
    except Exception as exc:
        logger.warning("Failed to delete from '%s': %s", collection_name, exc)
