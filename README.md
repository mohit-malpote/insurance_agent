# 🛡️ Enterprise Insurance Copilot RAG System & AI Recommendation Engine

An enterprise-grade Retrieval-Augmented Generation (RAG) copilot designed for health and general insurance policy query answering, policy comparison, and personalized demographic recommendations.

---

## 🏗️ System Architecture

```
                                +-----------------------------------+
                                |     Streamlit 3-Tab UI App        |
                                | (QA / Comparison / Recommender)   |
                                +-----------------+-----------------+
                                                  |
                +---------------------------------+---------------------------------+
                |                                 |                                 |
                v                                 v                                 v
   +------------------------+        +------------------------+        +------------------------+
   |   Redis Rate Limiter   |        |   Gemini 1.5 Flash     |        |   LangSmith Tracing    |
   |   & Semantic Cache     |        |  Streaming Generator   |        |   & Evaluation Suite   |
   +------------------------+        +------------------------+        +------------------------+
                ^                                 ^                                 ^
                |                                 |                                 |
                +---------------------------------+---------------------------------+
                                                  |
                                                  v
                                +-----------------------------------+
                                |    Hybrid Search & Reranker       |
                                | - BM25 Full-Text + Cosine Dense   |
                                | - BAAI/bge-reranker-large         |
                                +-----------------+-----------------+
                                                  |
                                                  v
                                +-----------------------------------+
                                |   Neon PostgreSQL + pgvector      |
                                |  (HNSW vector index & GIN tsvector)|
                                +-----------------------------------+
```

---

## 🚀 Key Features

1. **📚 Tab 1: Policy QA & ELI5 Explainer**
   - Interactive chat interface powered by **Gemini 1.5 Flash** with streaming response tokens.
   - Grounded citations linking answers to exact page numbers (`[Policy: Star Health, Page 14]`).
   - Plain-English **ELI5 (Explain Like I'm 5)** summarizer for non-technical policy buyers.
   - Upload custom PDF policy documents in real-time.

2. **⚖️ Tab 2: Dual-Policy Comparison Engine**
   - Side-by-side feature matrix comparing any two insurance policies.
   - Evaluates Room Rent Capping, Pre/Post Hospitalization, PED Waiting Periods, and Co-Payment rules.

3. **💡 Tab 3: AI Policy Recommender**
   - Customer demographic match scoring calculator (Age, Family size, Budget, Pre-existing ailments).
   - Returns policy compatibility scores (%), pros, cons, and tailored policy suggestions.

4. **⚡ Speed & Observability Layer**
   - **Redis**: Sliding-window IP rate limiting (15 req/min), prompt response caching, and chat history storage.
   - **LangSmith**: Full trace telemetry and RAG evaluation benchmarks (`Insurance_Copilot_Eval_Set`).

---

## 🛠️ Quick Start Setup Guide

### 1. Prerequisites
- Python 3.11+
- PostgreSQL database instance (or free tier [Neon.tech](https://neon.tech) account with `pgvector` enabled)
- Redis server (optional; app automatically falls back to in-memory mode if offline)

### 2. Environment Setup
Clone the repository and copy the environment template:
```bash
cp .env.example .env
```
Fill in your credentials in `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key
NEON_DATABASE_URL=postgresql://user:password@ep-sample.aws.neon.tech/neondb?sslmode=require
REDIS_URL=redis://localhost:6379/0
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 📊 Database Initialization & Sample Data Ingestion

### Step 1: Run PostgreSQL Database Schema Migration
Initialize the database tables, HNSW vector index, and BM25 full-text indexes:
```bash
# Execute schema script on Neon database via psql or python runner
python -c "from src.db.neon_client import NeonClient; NeonClient().init_schema()"
```

### Step 2: Ingest Sample Insurance Policy Documents
Generate and ingest 10 preloaded insurance policy documents (Star Health, HDFC ERGO, Niva Bupa, Care Health, Aditya Birla, ICICI Lombard, Bajaj Allianz, ManipalCigna, TATA AIG, SBI General):
```bash
python data/policies/ingest.py
```

---

## 🖥️ Running the Application Natively

Launch the Streamlit web interface:
```bash
streamlit run app.py
```
Open your web browser at `http://localhost:8501`.

---

## 🐳 Docker & Docker Compose Deployment

Run the complete containerized stack (Streamlit App + Redis Container):

```bash
# Build and start services in background
docker-compose up --build -d

# View container logs
docker-compose logs -f app
```
Access the application at `http://localhost:8501`.

---

## 📈 Running LangSmith Evaluation Benchmark

Execute the evaluation script to test RAG precision, faithfulness, and ground truth accuracy:
```bash
python src/evaluation/langsmith_eval.py
```
View full trace reports and dataset benchmarks on your [LangSmith Dashboard](https://smith.langchain.com).
