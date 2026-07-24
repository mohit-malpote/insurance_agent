# 🛡️ Enterprise Insurance Copilot Architecture Diagram (Mermaid.js)

This file contains the detailed architecture diagram for the **Enterprise Insurance Copilot RAG System & AI Recommendation Engine**. 

You can copy the Mermaid code below and import it directly into **Excalidraw** or any other Mermaid-rendering tool (like Mermaid Live Editor, GitHub, Notion, etc.).

---

## 🎨 How to import this into Excalidraw
1. Copy the code block under the **Mermaid.js Code** section below.
2. Go to [Excalidraw](https://excalidraw.com/).
3. In the sidebar menu (or "More tools" / "Insert" panel), look for **Mermaid to diagram** (or click the three bars -> "Insert" -> "Mermaid").
4. Paste the copied code into the text area.
5. Click **Insert** or **Generate**. Excalidraw will automatically render it as editable shapes!

---

## 📊 Mermaid.js Code

```mermaid
flowchart TD
    %% Node Styles
    classDef ui fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0F172A;
    classDef logic fill:#FEF9C3,stroke:#CA8A04,stroke-width:2px,color:#0F172A;
    classDef db fill:#DCFCE7,stroke:#15803D,stroke-width:2px,color:#0F172A;
    classDef ai fill:#F3E8FF,stroke:#7E22CE,stroke-width:2px,color:#0F172A;
    classDef cache fill:#FEE2E2,stroke:#DC2626,stroke-width:2px,color:#0F172A;
    classDef trace fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#0F172A;

    %% Streamlit UI Layer
    subgraph UI_Layer ["Streamlit Frontend Layer (app.py)"]
        UI_QA["Tab 1: Policy QA Chat & PDF Upload"]:::ui
        UI_Comp["Tab 2: Side-by-side Policy Comparison"]:::ui
        UI_Rec["Tab 3: AI Policy Recommender & Profiles"]:::ui
        UI_Float["WhatsApp/Meta AI Styled Float Button"]:::ui
    end

    %% Redis Cache & Rate Limiting Layer
    subgraph Cache_Layer ["Redis Cache & Rate Limiting (src/db/redis_client.py)"]
        Redis_Limit["Sliding Window Rate Limiter <br> (zremrangebyscore / zadd)"]:::cache
        Redis_Cache["Response & ELI5 Cache <br> (cache:prompt / cache:summary)"]:::cache
        Redis_Comp["Comparison Cache <br> (cache:comparison:id_a:id_b)"]:::cache
        Redis_Hist["Chat Session History <br> (RedisChatMessageHistory)"]:::cache
    end

    %% Observability Layer
    subgraph Obs_Layer ["LangSmith Observability (src/evaluation/langsmith_eval.py)"]
        LS_Trace["LangSmith Client <br> (Trace Triggers & Benchmarks)"]:::trace
    end

    %% PDF Ingestion Pipeline
    subgraph Ingestion_Pipeline ["PDF Document Ingestion Pipeline"]
        PDF_In["PDF Document Upload"]:::ui
        Doc_Load["Document Loader <br> (src/ingestion/document_loader.py)"]:::logic
        Chunker["Document Chunker <br> (src/ingestion/chunker.py)"]:::logic
        Embed_Gen["Embedding Generator <br> (models/gemini-embedding-001)"]:::ai
    end

    %% Database Storage Layer
    subgraph DB_Layer ["Database Storage Layer (src/db/neon_client.py)"]
        Postgres_DB["Neon PostgreSQL <br> (pgvector & GIN tsvector)"]:::db
        SQL_Fallback["SQLite Fallback Database <br> (data/insurance_docs.db)"]:::db
    end

    %% RAG Retrieval & Reranking Layer
    subgraph RAG_Pipeline ["RAG Retrieval & Reranking (src/chains/retriever.py)"]
        Hybrid_Ret["Hybrid Search Engine <br> (NeonClient.hybrid_search)"]:::logic
        BM25_Search["BM25 Keyword Search <br> (tsvector GIN Index)"]:::db
        Cosine_Search["Dense Vector Similarity <br> (pgvector Cosine Distance)"]:::db
        Reranker["Cross-Encoder Reranker <br> (BAAI/bge-reranker-large)"]:::ai
    end

    %% LLM Processing & Generation Chains
    subgraph LLM_Chains ["AI Orchestration & LLM Chains"]
        Condense_Chain["Condense Question Chain <br> (History + Query rewriting)"]:::ai
        Generator_Chain["RAG Generator <br> (src/chains/generator.py)"]:::ai
        ELI5_Chain["ELI5 Summarizer <br> (src/chains/eli5_summarizer.py)"]:::ai
        Comp_Chain["Comparison Chain <br> (src/chains/comparison_chain.py)"]:::ai
        Rec_Chain["Policy Recommender Chain <br> (src/chains/recommender_chain.py)"]:::ai
        Gemini_LLM["Google Gemini API <br> (gemini-3.5-flash-lite)"]:::ai
    end

    %% Connections
    
    %% User Interactions & Security
    UI_QA -->|"1. Rate Limit Check"| Redis_Limit
    UI_Comp -->|"1. Rate Limit Check"| Redis_Limit
    UI_Rec -->|"1. Rate Limit Check"| Redis_Limit

    %% Ingestion Flow
    UI_QA -->|"Upload custom PDF"| PDF_In
    PDF_In --> Doc_Load
    Doc_Load --> Chunker
    Chunker -->|"Generate 768d vectors"| Embed_Gen
    Embed_Gen -->|"Store text & embeddings"| DB_Layer

    %% Database Router
    DB_Layer -->|"Primary DB Write/Read"| Postgres_DB
    DB_Layer -.->|"Fallback if PG offline"| SQL_Fallback

    %% QA Chat Flow
    UI_QA -->|"Send Message / Question"| Condense_Chain
    Condense_Chain -->|"Fetch Session History"| Redis_Hist
    Condense_Chain -->|"Rewrite standalone query"| Hybrid_Ret
    
    %% Retrieval Flow
    Hybrid_Ret -->|"Compute Cosine Distance"| Cosine_Search
    Hybrid_Ret -->|"Compute Full-Text Match"| BM25_Search
    Cosine_Search -->|"Query Vectors"| Postgres_DB
    BM25_Search -->|"Query Keywords"| Postgres_DB
    
    Postgres_DB -->|"Return Top 10 Chunks"| Hybrid_Ret
    Hybrid_Ret -->|"Re-score candidate pairs"| Reranker
    Reranker -->|"Select Top 3 Chunks"| Generator_Chain

    %% LLM Generation & Caching
    Generator_Chain -->|"Check exact cache"| Redis_Cache
    Generator_Chain -->|"Construct System Context Prompt"| Gemini_LLM
    Gemini_LLM -->|"Stream Response Tokens"| UI_QA
    Gemini_LLM -->|"Append Conversation"| Redis_Hist
    Gemini_LLM -->|"Write to Cache"| Redis_Cache

    %% ELI5 Flow
    UI_QA -->|"Trigger ELI5 Explainer"| ELI5_Chain
    ELI5_Chain -->|"Check cached summary"| Redis_Cache
    ELI5_Chain -->|"Retrieve policy content"| Hybrid_Ret
    ELI5_Chain -->|"Prompt Simple Explanation"| Gemini_LLM
    Gemini_LLM -->|"Display ELI5 response"| UI_QA
    Gemini_LLM -->|"Cache Summary"| Redis_Cache

    %% Comparison Flow
    UI_Comp -->|"Compare Selected Policies"| Comp_Chain
    Comp_Chain -->|"Check comparison cache"| Redis_Comp
    Comp_Chain -->|"Retrieve contexts (A & B)"| Hybrid_Ret
    Comp_Chain -->|"Form comparison prompt"| Gemini_LLM
    Gemini_LLM -->|"Display matrix table"| UI_Comp
    Gemini_LLM -->|"Cache comparison table"| Redis_Comp

    %% Recommender Flow
    UI_Rec -->|"Onboard / Profile submit"| DB_Layer
    UI_Rec -->|"Get Policy Suggestion"| Rec_Chain
    Rec_Chain -->|"Retrieve match policies"| Hybrid_Ret
    Rec_Chain -->|"Compute match matrix"| Gemini_LLM
    Gemini_LLM -->|"Show Compatibility Score (%)"| UI_Rec

    %% Observability Tracking
    Gemini_LLM -.->|"Trace Log Execution"| LS_Trace
```

---

## 🏛️ Component Explanations

1. **Streamlit Frontend (`app.py`)**: Hosts the primary three-tab interface. It manages real-time UI interactions, rendering streaming responses, file uploads, page-wise citations, and displays policy comparisons and AI recommendation match scores. It also includes the WhatsApp-style floating chat bubble.
2. **Caching & Rate Limiting Layer (`src/db/redis_client.py`)**:
   - **Rate Limiter**: Implements a sliding window rate limiter in Redis using sorted sets (`ZREMRANGEBYSCORE`/`ZADD`), enforcing a rate limit of 15 requests per minute per IP/Session.
   - **Prompt Cache**: Caches Gemini's final response for exact matching queries.
   - **Comparison/Summary Cache**: Caches ELI5 summaries and policy comparison tables permanently to avoid calling the LLM multiple times for the same documents.
   - **History Storage**: Records and retrieves message histories (`RedisChatMessageHistory`) to preserve chat sessions.
3. **PDF Ingestion Pipeline**:
   - **Document Loader (`src/ingestion/document_loader.py`)**: Parses PDFs and retains metadata such as document names and page numbers.
   - **Chunker (`src/ingestion/chunker.py`)**: Uses `RecursiveCharacterTextSplitter` to break the content into manageable chunks with overlap.
   - **Embedding Generator**: Generates 768-dimensional embeddings using Gemini's embedding model (`gemini-embedding-001`).
4. **Database Storage Layer (`src/db/neon_client.py`)**:
   - **Neon PostgreSQL**: Stores the document chunks, JSONB metadata, embeddings vector, and a generated `tsvector` column for keyword search.
   - **SQLite Fallback**: If Postgres is offline, the system seamlessly routes operations to a local SQLite database (`data/insurance_docs.db`).
5. **RAG Retrieval & Reranking (`src/chains/retriever.py`)**:
   - **Hybrid Search**: Performs a weighted blend of dense vector cosine similarity (using `pgvector`) and keyword-based search (using `tsvector` with a GIN index).
   - **Cross-Encoder Reranker**: Employs `BAAI/bge-reranker-large` to re-rank the top 10 retrieved chunks, ensuring that the top 3 final chunks sent to the LLM are of the highest relevance.
6. **Orchestration Chains**:
   - **Condense Question**: Rewrites conversational questions into standalone queries based on history.
   - **RAG Generator**: Takes top chunks, system prompt, profile, and history to generate streaming response tokens via Gemini.
   - **ELI5 Summarizer**: Translates dense legal policy text into plain English.
   - **Comparison Chain**: Compares benefits and clauses side-by-side.
   - **Recommender Chain**: Computes profile match scores (%) and highlights pros/cons.
7. **Observability**: Interconnects with LangSmith for logging latency, trace tracking, and prompt optimization.
