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

### 1. High-Level System Architecture Overview

```mermaid
flowchart TD
    %% Node Styles
    classDef ui fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0F172A;
    classDef logic fill:#FEF9C3,stroke:#CA8A04,stroke-width:2px,color:#0F172A;
    classDef db fill:#DCFCE7,stroke:#15803D,stroke-width:2px,color:#0F172A;
    classDef ai fill:#F3E8FF,stroke:#7E22CE,stroke-width:2px,color:#0F172A;
    classDef cache fill:#FEE2E2,stroke:#DC2626,stroke-width:2px,color:#0F172A;
    classDef trace fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#0F172A;

    subgraph UI_Layer ["Streamlit UI Layer"]
        UI["Streamlit Frontend (app.py)"]:::ui
    end

    subgraph Cache_Limiting ["Cache & Rate Limiting"]
        Redis["Redis Cache & Limiter"]:::cache
    end

    subgraph RAG_AI ["RAG & AI Orchestration"]
        Ingestion["Ingestion Pipeline"]:::logic
        Retrieval["RAG Retrieval & Rerank"]:::logic
        Chains["AI Chains & Gemini LLM"]:::ai
    end

    subgraph DB_Layer ["Database Storage Layer"]
        DB["Neon PostgreSQL / SQLite Fallback"]:::db
    end

    subgraph Obs_Layer ["Observability Layer"]
        LangSmith["LangSmith Monitoring"]:::trace
    end

    %% High-level relationships
    UI <-->|"Request / Session & Cache Check"| Redis
    UI -->|"Upload PDF"| Ingestion
    Ingestion -->|"Store Vectors & Text"| DB
    UI -->|"Query / Action"| Chains
    Chains -->|"Retrieve Context"| Retrieval
    Retrieval -->|"Hybrid Query"| DB
    Chains <-->|"Cache Responses"| Redis
    Chains -.->|"Log Traces"| LangSmith
```


### 2. PDF Document Ingestion Pipeline

```mermaid
flowchart TD
    %% Node Styles
    classDef ui fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0F172A;
    classDef logic fill:#FEF9C3,stroke:#CA8A04,stroke-width:2px,color:#0F172A;
    classDef db fill:#DCFCE7,stroke:#15803D,stroke-width:2px,color:#0F172A;
    classDef ai fill:#F3E8FF,stroke:#7E22CE,stroke-width:2px,color:#0F172A;

    %% Node Declarations
    UI["Tab 1: Policy QA Chat (PDF Upload)"]:::ui
    Loader["Document Loader <br> (src/ingestion/document_loader.py)"]:::logic
    Chunker["Document Chunker <br> (src/ingestion/chunker.py)"]:::logic
    Embed["Embedding Generator <br> (models/gemini-embedding-001)"]:::ai
    DB_Router{"Database Router <br> (src/db/neon_client.py)"}:::logic
    Neon["Neon PostgreSQL <br> (pgvector & GIN index)"]:::db
    SQLite["SQLite Fallback Database <br> (data/insurance_docs.db)"]:::db

    %% Links
    UI -->|"1. Upload File"| Loader
    Loader -->|"2. Parse Pages & Metadata"| Chunker
    Chunker -->|"3. Recursive Text Splitting"| Embed
    Embed -->|"4. Generate 768d Vectors"| DB_Router
    DB_Router -->|"Primary Write"| Neon
    DB_Router -.->|"Fallback if Neon offline"| SQLite
```


### 3. Policy QA & RAG Retrieval Flow

```mermaid
flowchart TD
    %% Node Styles
    classDef ui fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0F172A;
    classDef logic fill:#FEF9C3,stroke:#CA8A04,stroke-width:2px,color:#0F172A;
    classDef db fill:#DCFCE7,stroke:#15803D,stroke-width:2px,color:#0F172A;
    classDef ai fill:#F3E8FF,stroke:#7E22CE,stroke-width:2px,color:#0F172A;
    classDef cache fill:#FEE2E2,stroke:#DC2626,stroke-width:2px,color:#0F172A;
    classDef trace fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#0F172A;

    %% Node Declarations
    UI["Tab 1: Chat Input"]:::ui
    Limit["Sliding Window Rate Limiter"]:::cache
    Condense["Condense Question Chain <br> (src/chains/prompts.py)"]:::ai
    Hist["Chat Session History <br> (RedisChatMessageHistory)"]:::cache
    Hybrid["Hybrid Search Engine <br> (src/chains/retriever.py)"]:::logic
    Cosine["Cosine Distance Search <br> (pgvector)"]:::db
    BM25["Full-Text Keyword Search <br> (tsvector GIN)"]:::db
    DB["Neon PostgreSQL / SQLite"]:::db
    Rerank["Cross-Encoder Reranker <br> (bge-reranker-large)"]:::ai
    Generator["RAG Generator Chain <br> (src/chains/generator.py)"]:::ai
    Cache_Check{"Cache Hit?"}
    Return_Cache["Retrieve Cached Answer"]:::cache
    Gemini["Google Gemini API <br> (gemini-3.5-flash-lite)"]:::ai
    Response_Cache["Response Cache <br> (cache:prompt)"]:::cache
    LangSmith["LangSmith Client"]:::trace

    %% Flow / Links
    UI -->|"1. Submit Question"| Limit
    Limit -->|"Passed Rate Limit Check"| Condense
    Condense <-->|"Fetch History"| Hist
    Condense -->|"2. Standalone Query"| Hybrid
    
    subgraph Hybrid_Retrieval ["Hybrid Retrieval"]
        Hybrid -->|"Dense Vector Query"| Cosine
        Hybrid -->|"Keyword Query"| BM25
        Cosine -->|"Query Chunks"| DB
        BM25 -->|"Query Keywords"| DB
    end
    
    DB -->|"Return Top 10 Candidates"| Rerank
    Rerank -->|"3. Top 3 Relevant Chunks"| Generator
    Generator -->|"4. Cache Check"| Cache_Check
    
    Cache_Check -->|"Yes"| Return_Cache
    Cache_Check -->|"No"| Gemini
    
    Return_Cache -->|"Render stream"| UI
    
    Gemini -->|"5. Generate Streaming Response"| UI
    Gemini -->|"Update History"| Hist
    Gemini -->|"Save to Cache"| Response_Cache
    Gemini -.->|"Trace Log"| LangSmith
```


### 4. Comparisons, Recommendations, & ELI5 Explainer

```mermaid
flowchart TD
    %% Node Styles
    classDef ui fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0F172A;
    classDef logic fill:#FEF9C3,stroke:#CA8A04,stroke-width:2px,color:#0F172A;
    classDef db fill:#DCFCE7,stroke:#15803D,stroke-width:2px,color:#0F172A;
    classDef ai fill:#F3E8FF,stroke:#7E22CE,stroke-width:2px,color:#0F172A;
    classDef cache fill:#FEE2E2,stroke:#DC2626,stroke-width:2px,color:#0F172A;

    %% Node Declarations
    UI_Comp["Tab 2: Side-by-side Comparison"]:::ui
    UI_Rec["Tab 3: AI Recommender"]:::ui
    UI_QA["Tab 1: ELI5 Trigger"]:::ui
    Comp_Chain["Comparison Chain <br> (src/chains/comparison_chain.py)"]:::ai
    Rec_Chain["Policy Recommender Chain <br> (src/chains/recommender_chain.py)"]:::ai
    ELI5_Chain["ELI5 Summarizer Chain <br> (src/chains/eli5_summarizer.py)"]:::ai
    Cache_Comp{"Comparison Cache <br> (cache:comparison:id_a:id_b)"}:::cache
    Cache_ELI5{"Summary Cache <br> (cache:summary)"}:::cache
    Retrieve_Comp["Retrieve contexts A & B <br> (Hybrid Search)"]:::logic
    Retrieve_ELI5["Retrieve policy content <br> (Hybrid Search)"]:::logic
    Retrieve_Rec["Retrieve Candidate Policies <br> (Hybrid Search)"]:::logic
    Gemini_Comp["Gemini LLM <br> (Generate comparison matrix)"]:::ai
    Gemini_ELI5["Gemini LLM <br> (Generate simple summary)"]:::ai
    Gemini_Rec["Gemini LLM <br> (Compute Compatibility Scores)"]:::ai

    %% Links
    UI_Comp -->|"Compare Policies"| Comp_Chain
    UI_Rec -->|"Submit Profile & Request Suggestion"| Rec_Chain
    UI_QA -->|"Request Simplification"| ELI5_Chain

    Comp_Chain -->|"Check Cache"| Cache_Comp
    ELI5_Chain -->|"Check Cache"| Cache_ELI5
    
    Cache_Comp -->|"Miss"| Retrieve_Comp
    Cache_ELI5 -->|"Miss"| Retrieve_ELI5

    Retrieve_Comp --> Gemini_Comp
    Retrieve_ELI5 --> Gemini_ELI5
    
    Rec_Chain -->|"Retrieve matching policies"| Retrieve_Rec
    Retrieve_Rec --> Gemini_Rec

    Gemini_Comp -->|"Cache result & Display matrix table"| UI_Comp
    Cache_Comp -->|"Hit"| UI_Comp
    
    Gemini_ELI5 -->|"Cache summary & Display simplified text"| UI_QA
    Cache_ELI5 -->|"Hit"| UI_QA
    
    Gemini_Rec -->|"Display Compatibility Score (%)"| UI_Rec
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
