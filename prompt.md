# MASTER SYSTEM INSTRUCTION: BUILD AN ENTERPRISE INSURANCE COPILOT RAG SYSTEM

## PROJECT OVERVIEW
Act as a Principal AI Engineer. Build an enterprise-grade Retrieval-Augmented Generation (RAG) system called "Insurance Copilot & Recommendation Engine". 

### TECH STACK
- **Frontend UI**: Streamlit (3-Tab Application)
- **Vector Database**: Neon PostgreSQL with `pgvector` extension
- **Embedding Model**: Gemini `text-embedding-004` (768 dimensions)
- **Chat/LLM Model**: Gemini 1.5 Flash (`gemini-1.5-flash`)
- **Speed & Security Layer**: Redis (Sliding-window Rate Limiting, `RedisSemanticCache`, `RedisChatMessageHistory`)
- **Observability & Evaluation**: LangSmith (`LANGCHAIN_TRACING_V2=true` + LangSmith Dataset & Evaluators)
- **Reranker**: Cross-Encoder (`BAAI/bge-reranker-large` via sentence-transformers)
- **Containerization & Deployment**: Docker & Docker Compose (Local containerized deployment)

---

## REPOSITORY STRUCTURE TO CREATE

Generate all required folders and files with clean, production-quality Python code:

insurance-rag-copilot/
├── .env.example
├── .dockerignore
├── Dockerfile                     # Multi-stage Python 3.11 container configuration
├── docker-compose.yml             # Local orchestrated stack (App + Redis Container)
├── requirements.txt
├── schema.sql
├── data/
│   └── policies/                  # Directory for 10 preloaded policy PDFs + ingestion runner
├── src/
│   ├── __init__.py
│   ├── db/
│   │   ├── __init__.py
│   │   ├── neon_client.py         # Neon pgvector connection & hybrid search (Dense + BM25)
│   │   └── redis_client.py        # Redis rate limiter, semantic cache, & chat memory
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── document_loader.py     # PDF loader & metadata tagger
│   │   └── chunker.py             # Semantic Chunking / Recursive Character Splitter
│   ├── chains/
│   │   ├── __init__.py
│   │   ├── retriever.py           # Hybrid search + BGE Cross-Encoder Reranker
│   │   ├── prompts.py             # System prompts with strict citation & grounding rules
│   │   ├── generator.py           # Context injection, citation formatter & LLM chain
│   │   ├── eli5_summarizer.py     # Plain-English policy explainer
│   │   ├── comparison_chain.py    # Side-by-side policy matrix builder
│   │   └── recommender_chain.py   # Demographic match calculator
│   └── evaluation/
│       ├── __init__.py
│       └── langsmith_eval.py      # LangSmith dataset builder & evaluator execution
├── app.py                         # Streamlit UI (Tab 1: QA/ELI5, Tab 2: Compare, Tab 3: AI Recommender)
└── README.md                      # Comprehensive setup, architecture diagram, & LangSmith evaluation report

---

## DETAILED FILE SPECIFICATIONS

### 1. `schema.sql`
Create a PostgreSQL schema for Neon with:
- `vector` extension enabled (`CREATE EXTENSION IF NOT EXISTS vector;`).
- Table `insurance_docs`: 
  - `id` (UUID, PRIMARY KEY)
  - `policy_id` (VARCHAR(100), INDEXED)
  - `policy_name` (VARCHAR(255))
  - `is_preloaded` (BOOLEAN, DEFAULT FALSE)
  - `user_session_id` (VARCHAR(100), INDEXED)
  - `content` (TEXT, NOT NULL)
  - `metadata` (JSONB)
  - `embedding` (VECTOR(768))
- HNSW index on `embedding` (`vector_cosine_ops`).
- Generated `tsvector` column and GIN index for full-text keyword search (`BM25`).

### 2. `requirements.txt`
Include: `streamlit`, `langchain`, `langchain-google-genai`, `langchain-community`, `langchain-postgres`, `langsmith`, `redis`, `psycopg2-binary`, `pgvector`, `sentence-transformers`, `ragas`, `datasets`, `pypdf`, `python-dotenv`, `pandas`.

### 3. `src/db/redis_client.py`
Implement `RedisManager`:
- `check_rate_limit(user_ip, limit=15, window=60)` using Redis `INCR` and `EXPIRE`.
- Integration for `RedisSemanticCache` using Gemini `text-embedding-004`.
- Redis-backed conversational message history per session (`RedisChatMessageHistory`).

### 4. `src/db/neon_client.py` & `src/chains/retriever.py`
- Initialize `PGVector` connection to Neon with Gemini `text-embedding-004`.
- Implement `retrieve_and_rerank()`:
  1. Fetch Top-10 candidate chunks via Hybrid Search (Dense similarity + BM25) filtering by `policy_id` / `user_session_id`.
  2. Re-rank candidate chunks using `BAAI/bge-reranker-large` Cross-Encoder.
  3. Return Top-3 context chunks with relevance scores.

### 5. `src/chains/prompts.py` & `src/chains/generator.py` (PROMPT & GENERATION LAYER)
Implement the generation stage after returning Top-3 context chunks:
- **Prompt Injection:** Construct system prompts that force strict grounding on retrieved chunks.
- **Citation Guardrails:** Force the model to cite exact source metadata (e.g., `[Policy: Star Health, Page 14, Section 3.2]`).
- **Refusal Behavior:** Instruct the LLM to explicitly state if information is missing from the policy context rather than guessing or hallucinating.
- **Streaming Output:** Connect Gemini 1.5 Flash with token streaming enabled for Streamlit UI integration.

### 6. `app.py` (Streamlit UI Layout)
Build a clean, high-contrast Streamlit interface with 3 navigation tabs:
- **Tab 1: 📚 Policy QA & ELI5 Explainer**: Select from 10 pre-loaded policies or upload a custom PDF. Show plain-English breakdown + interactive chat with page citations.
- **Tab 2: ⚖️ Dual-Policy Comparison Engine**: Select any 2 policies (pre-loaded or custom) and generate a Markdown matrix comparing Room Rent Caps, Pre/Post Hospitalization, Pre-existing Disease Waiting Periods, and Co-payments.
- **Tab 3: 💡 AI Policy Recommender**: User inputs Age, Family Size, Budget, and Pre-existing Conditions. The agent queries Neon, scores policy compatibility (%), and highlights key pros/cons.

### 7. `src/evaluation/langsmith_eval.py` (LANGSMITH EVALUATION & BENCHMARKING)
- Use **LangSmith SDK** (`langsmith.Client`) to programmatically create an evaluation dataset (`Insurance_Copilot_Eval_Set`).
- Implement custom string evaluators and RAGAS metrics wrapped in LangSmith evaluators (`QA correctness`, `Faithfulness`, `Context Precision`).
- Run experiments tracking **Baseline Model** vs **Advanced Model (Hybrid Search + Reranker + Redis)**, outputting comparative visual trace reports directly to the LangSmith Dashboard.

### 8. `Dockerfile` & `docker-compose.yml` (CONTAINERIZATION)
- **`Dockerfile`**: Lightweight `python:3.11-slim` base image, set working directory to `/app`, install system dependencies, copy `requirements.txt`, install dependencies, expose port `8501`, and set entry point `streamlit run app.py --server.port=8501 --server.address=0.0.0.0`.
- **`.dockerignore`**: Exclude `.git`, `__pycache__`, `.env`, `.venv`, and temporary PDFs.
- **`docker-compose.yml`**: Orchestrate the Streamlit container and a local `redis:7-alpine` container, binding port `6379` for local Redis caching and rate-limiting.

---

## EXECUTION INSTRUCTIONS
1. Write code in clean modular files with error handling and logging.
2. Ensure environment variables (`GEMINI_API_KEY`, `NEON_DATABASE_URL`, `REDIS_URL`, `LANGCHAIN_TRACING_V2=true`, `LANGCHAIN_API_KEY`) are loaded via `python-dotenv`.
3. Provide instructions in `README.md` to:
   - Run database migrations (`schema.sql`).
   - Ingest sample policy PDFs.
   - Run the application natively via `streamlit run app.py`.
   - Build and run the local container stack via `docker-compose up --build -d`.