import logging
from typing import List, Dict, Any, Optional
from src.db.neon_client import NeonClient

logger = logging.getLogger(__name__)

# Cross-Encoder lazy singleton loader
_CROSS_ENCODER_MODEL = None
_CROSS_ENCODER_FAILED = False

def get_cross_encoder():
    global _CROSS_ENCODER_MODEL, _CROSS_ENCODER_FAILED
    if _CROSS_ENCODER_MODEL is not None:
        return _CROSS_ENCODER_MODEL
    if _CROSS_ENCODER_FAILED:
        return None

    try:
        from sentence_transformers import CrossEncoder
        logger.info("Loading Cross-Encoder model BAAI/bge-reranker-large...")
        _CROSS_ENCODER_MODEL = CrossEncoder("BAAI/bge-reranker-large", max_length=512)
        return _CROSS_ENCODER_MODEL
    except Exception as e:
        logger.warning("Could not load BAAI/bge-reranker-large (%s). Falling back to hybrid score ranking.", e)
        _CROSS_ENCODER_FAILED = True
        return None

class HybridRerankRetriever:
    """
    RAG Retriever that performs:
    1. Dense + BM25 Hybrid Search on Neon pgvector (Top-10 candidate chunks)
    2. BAAI/bge-reranker-large Cross-Encoder Reranking
    3. Truncation to Top-K final context chunks
    """
    def __init__(self, neon_client: Optional[NeonClient] = None):
        self.neon_client = neon_client or NeonClient()

    def retrieve_and_rerank(
        self,
        query: str,
        policy_id: Optional[str] = None,
        user_session_id: Optional[str] = None,
        top_k_initial: int = 10,
        top_k_final: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieves candidate chunks using Neon Hybrid Search and re-ranks them using Cross-Encoder.
        Returns top_k_final chunks with updated 'rerank_score'.
        """
        # Step 1: Fetch candidate chunks via Hybrid Search (Dense + BM25)
        candidates = self.neon_client.hybrid_search(
            query=query,
            policy_id=policy_id,
            user_session_id=user_session_id,
            top_k=top_k_initial,
            alpha=0.5
        )

        if not candidates:
            logger.info("No candidates returned from Hybrid Search.")
            return []

        # Step 2: Re-rank using BGE Cross-Encoder
        reranker = get_cross_encoder()
        if reranker:
            try:
                pairs = [[query, c["content"]] for c in candidates]
                scores = reranker.predict(pairs)
                
                for idx, score in enumerate(scores):
                    candidates[idx]["rerank_score"] = float(score)

                # Sort by Cross-Encoder score descending
                candidates.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
            except Exception as e:
                logger.error("Error during cross-encoder reranking: %s", e)
                for c in candidates:
                    c["rerank_score"] = float(c.get("hybrid_score", 0))
        else:
            # Fallback to hybrid score
            for c in candidates:
                c["rerank_score"] = float(c.get("hybrid_score", 0))

        # Step 3: Return top_k_final candidate chunks
        top_chunks = candidates[:top_k_final]
        logger.info("Retrieved and reranked %d final chunks for query: %s", len(top_chunks), query[:50])
        return top_chunks
