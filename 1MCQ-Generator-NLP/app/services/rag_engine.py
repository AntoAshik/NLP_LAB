"""
app/services/rag_engine.py — RAG (Retrieval-Augmented Generation) engine.

This module handles:
  1. Embedding text chunks using sentence-transformers.
  2. Storing embeddings in a ChromaDB in-memory vector store.
  3. Retrieving the most relevant chunks for a given query.

The RAG pipeline ensures that only the most relevant portions of a
document are sent to the LLM, producing higher-quality MCQs.
"""

import uuid
from typing import Optional
import chromadb
from sentence_transformers import SentenceTransformer

# ── Singleton-style module-level state ─────────────────────────────────────────
_embedding_model: Optional[SentenceTransformer] = None
_chroma_client: Optional[chromadb.Client] = None


def _get_embedding_model() -> SentenceTransformer:
    """Lazily load the sentence-transformers model (cached after first call)."""
    global _embedding_model
    if _embedding_model is None:
        # 'all-MiniLM-L6-v2' is small (~80 MB) and fast, good for prototyping.
        _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedding_model


def _get_chroma_client() -> chromadb.Client:
    """Returns a ChromaDB in-memory client (no persistence needed for this app)."""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.Client()
    return _chroma_client


def build_vector_store(chunks: list[str], collection_name: Optional[str] = None) -> str:
    """
    Embeds a list of text chunks and stores them in a ChromaDB collection.

    Args:
        chunks:          List of text chunk strings.
        collection_name: Optional name for the collection.
                         A unique name is generated if not provided.

    Returns:
        The collection name (used later for retrieval).
    """
    if not collection_name:
        collection_name = f"doc_{uuid.uuid4().hex[:12]}"

    model = _get_embedding_model()
    client = _get_chroma_client()

    # Delete collection if it already exists (fresh start for each upload)
    try:
        client.delete_collection(name=collection_name)
    except Exception:
        pass

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )

    # Generate embeddings for all chunks
    embeddings = model.encode(chunks, show_progress_bar=False).tolist()

    # Add to ChromaDB
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=[{"chunk_index": i} for i in range(len(chunks))]
    )

    print(f"[RAG] Stored {len(chunks)} chunks in collection '{collection_name}'")
    return collection_name


def retrieve_relevant_chunks(
    query: str,
    collection_name: str,
    top_k: int = 5
) -> list[dict]:
    """
    Retrieves the top-k most relevant chunks for a given query.

    Args:
        query:           The query string (e.g. "generate questions about...").
        collection_name: Name of the ChromaDB collection to search.
        top_k:           Number of chunks to retrieve.

    Returns:
        A list of dicts, each with:
          - "text": the chunk content
          - "score": similarity score (lower distance = more relevant)
          - "chunk_index": original position of the chunk in the document
    """
    model = _get_embedding_model()
    client = _get_chroma_client()

    collection = client.get_collection(name=collection_name)

    # Embed the query
    query_embedding = model.encode([query], show_progress_bar=False).tolist()

    # Search
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(top_k, collection.count())
    )

    # Format results
    retrieved = []
    for i in range(len(results["documents"][0])):
        retrieved.append({
            "text": results["documents"][0][i],
            "score": results["distances"][0][i] if results["distances"] else 0,
            "chunk_index": results["metadatas"][0][i].get("chunk_index", i)
        })

    print(f"[RAG] Retrieved {len(retrieved)} chunks for query")
    return retrieved


def retrieve_diverse_chunks(
    collection_name: str,
    num_groups: int = 4,
    chunks_per_group: int = 2
) -> list[str]:
    """
    Retrieves a diverse set of chunks by querying for multiple topic areas.

    Instead of a single query, we sample different parts of the document
    to ensure MCQs cover a broad range of topics.

    Args:
        collection_name: Name of the ChromaDB collection.
        num_groups:      Number of distinct topic queries.
        chunks_per_group: Chunks to retrieve per query.

    Returns:
        A deduplicated list of chunk texts covering diverse topics.
    """
    client = _get_chroma_client()
    collection = client.get_collection(name=collection_name)

    total_chunks = collection.count()
    if total_chunks == 0:
        return []

    # If document is small, just return all chunks
    if total_chunks <= num_groups * chunks_per_group:
        all_data = collection.get()
        return all_data["documents"]

    # Strategy: use chunks from different positions as query seeds
    # This ensures we cover different parts of the document
    all_data = collection.get()
    seed_indices = _evenly_spaced_indices(total_chunks, num_groups)

    seen_ids = set()
    diverse_chunks = []

    for idx in seed_indices:
        seed_text = all_data["documents"][idx]

        # Use the seed chunk's content as a query to find similar content
        results = retrieve_relevant_chunks(
            query=seed_text,
            collection_name=collection_name,
            top_k=chunks_per_group
        )

        for r in results:
            chunk_id = r["chunk_index"]
            if chunk_id not in seen_ids:
                seen_ids.add(chunk_id)
                diverse_chunks.append(r["text"])

    return diverse_chunks


def cleanup_collection(collection_name: str) -> None:
    """Deletes a ChromaDB collection when it's no longer needed."""
    try:
        client = _get_chroma_client()
        client.delete_collection(name=collection_name)
        print(f"[RAG] Cleaned up collection '{collection_name}'")
    except Exception:
        pass


def _evenly_spaced_indices(total: int, count: int) -> list[int]:
    """Returns `count` evenly spaced indices from 0 to total-1."""
    if count >= total:
        return list(range(total))
    step = total / count
    return [int(i * step) for i in range(count)]
