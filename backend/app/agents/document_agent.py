"""
Document Agent — queries user's uploaded documents via RAG.

Retrieves relevant chunks from ChromaDB, then uses the LLM to
synthesise a coherent answer grounded in the retrieved context.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from app.agents.state import AgentState
from app.core.embeddings import get_embedder
from app.core.llm import get_llm
from app.core.vectorstore import query_collection

logger = logging.getLogger(__name__)

COLLECTION_NAME = "documents"


async def run_document_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: search user's documents and answer from context.
    """
    user_input = state.get("user_input", "")
    user_id = state.get("user_id", "")
    results = state.get("results", {})

    try:
        # Embed the query
        embedder = get_embedder()
        query_embedding = embedder.embed_query(user_input)

        # Search ChromaDB
        search_results = query_collection(
            collection_name=COLLECTION_NAME,
            query_embedding=query_embedding,
            n_results=5,
            where={"user_id": user_id} if user_id else None,
        )

        # Build context from retrieved chunks
        chunks = []
        if search_results["documents"] and search_results["documents"][0]:
            chunks = search_results["documents"][0]

        if not chunks:
            results["document"] = {
                "response": "No relevant documents found. Please upload documents first.",
                "sources": [],
            }
            state["results"] = results
            return state

        context = "\n\n---\n\n".join(chunks)

        # Use LLM to synthesise answer
        llm = get_llm()
        prompt = (
            "You are a helpful assistant. Answer the user's question based ONLY "
            "on the following document context. If the context does not contain "
            "enough information, say so clearly.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {user_input}\n\n"
            "Answer:"
        )

        response = await llm.ainvoke(prompt)
        answer = response.content if hasattr(response, "content") else str(response)

        results["document"] = {
            "response": answer,
            "sources": chunks[:3],  # top 3 chunks as sources
        }

    except Exception as exc:
        logger.error("Document agent error: %s", exc)
        results["document"] = {
            "response": f"Error querying documents: {str(exc)}",
            "sources": [],
        }

    state["results"] = results
    return state
