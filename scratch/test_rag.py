import os
import sys
import json
import sqlite3

# Add project root to sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from src.db.neon_client import NeonClient
from src.chains.retriever import HybridRerankRetriever
from src.chains.generator import RAGGenerator
from src.ingestion.document_loader import DocumentLoader
from src.ingestion.chunker import DocumentChunker

def test_flow():
    # Force SQLite fallback
    os.environ["NEON_DATABASE_URL"] = "" # Empty URL to trigger SQLite fallback
    
    db_path = os.path.join(BASE_DIR, "data", "test_insurance_docs.db")
    if os.path.exists(db_path):
        os.remove(db_path)
        
    print("Initializing NeonClient with local SQLite...")
    client = NeonClient()
    client.sqlite_db_path = db_path
    client.use_sqlite_fallback = True
    client._init_sqlite_schema()
    
    # Ingest policy_10.pdf
    pdf_path = os.path.join(BASE_DIR, "data", "policies", "policy_10.pdf")
    print(f"Ingesting {pdf_path}...")
    loader = DocumentLoader(file_path=pdf_path, policy_id="policy_10", policy_name="LIC New Jeevan Sathi")
    docs = loader.load()
    
    chunker = DocumentChunker(chunk_size=600, chunk_overlap=100)
    chunks = chunker.split_documents(docs)
    
    inserted = client.insert_documents(
        docs=chunks,
        policy_id="policy_10",
        policy_name="LIC New Jeevan Sathi",
        is_preloaded=False,
        user_session_id="test_session"
    )
    print(f"Successfully inserted {inserted} chunks into local database.")
    
    # Now retrieve
    retriever = HybridRerankRetriever(neon_client=client)
    
    query = "what do u mean by no policy shall be deemed"
    print(f"Retrieving for query: '{query}'")
    
    retrieved_chunks = retriever.retrieve_and_rerank(
        query=query,
        policy_id="policy_10",
        user_session_id="test_session",
        top_k_initial=10,
        top_k_final=3
    )
    
    print("\n--- Retrieved Chunks ---")
    for i, chunk in enumerate(retrieved_chunks):
        meta = chunk.get("metadata", {})
        print(f"Chunk {i+1} (Page {meta.get('page')}, Score: {chunk.get('rerank_score', 0):.4f}):")
        print(chunk["content"][:300])
        print("-" * 50)
        
    # Generate LLM response
    print("\nGenerating LLM response...")
    generator = RAGGenerator()
    ans = generator.generate_response(
        query=query,
        chunks=retrieved_chunks,
        session_id="test_session"
    )
    print("\nLLM Response:")
    print(ans)

if __name__ == "__main__":
    test_flow()
