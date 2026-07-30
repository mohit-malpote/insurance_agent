import os
import json
import sqlite3
import math
import logging
import hashlib
import uuid
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

def hash_password(password: str, salt: Optional[str] = None) -> str:
    if not salt:
        salt = uuid.uuid4().hex
    hashed = hashlib.sha256((password + salt).encode('utf-8')).hexdigest()
    return f"{salt}:{hashed}"

def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt, hashed = password_hash.split(":")
        return hash_password(password, salt).split(":")[1] == hashed
    except Exception:
        return False

try:
    import psycopg
    from psycopg.rows import dict_row
    USE_PSYCOPG3 = True
except ImportError:
    try:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        USE_PSYCOPG3 = False
    except ImportError:
        USE_PSYCOPG3 = None

from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()
logger = logging.getLogger(__name__)

class NeonClient:
    """
    Manages database storage for Insurance Copilot RAG.
    Primary: Neon PostgreSQL with pgvector (Dense Cosine + BM25 Full Text)
    Fallback: Local SQLite Vector Store (Automatic if PostgreSQL/OpenSSL fails)
    """
    def __init__(self, db_url: Optional[str] = None, api_key: Optional[str] = None):
        self.db_url = db_url or os.getenv("NEON_DATABASE_URL")
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.use_sqlite_fallback = False
        
        # Base directory for sqlite fallback database
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.sqlite_db_path = os.path.join(base_dir, "data", "insurance_docs.db")

        self.embeddings = None
        if self.api_key:
            try:
                self.embeddings = GoogleGenerativeAIEmbeddings(
                    model="models/gemini-embedding-001",
                    google_api_key=self.api_key,
                    output_dimensionality=768
                )
            except Exception as e:
                logger.error("Failed to initialize GoogleGenerativeAIEmbeddings: %s", e)

        # Test PostgreSQL connection on startup; switch to SQLite if unconnectable
        self._test_connection()

    def _test_connection(self):
        try:
            conn = self.get_connection(force_pg=True)
            # Create users table if not exists in Postgres
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS users (
                            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                            username VARCHAR(100) UNIQUE NOT NULL,
                            password_hash VARCHAR(255) NOT NULL,
                            age INTEGER,
                            family_members INTEGER,
                            budget NUMERIC,
                            pre_existing_conditions TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                    """)
                conn.commit()
            except Exception as pe:
                conn.rollback()
                logger.error("Failed to ensure PostgreSQL users table: %s", pe)
            finally:
                conn.close()
            self.use_sqlite_fallback = False
            logger.info("Connected to Neon PostgreSQL database and ensured users table exists.")
        except Exception as e:
            self.use_sqlite_fallback = True
            logger.warning("PostgreSQL connection failed (%s). Activated Local SQLite Vector Store fallback.", e)
            self._init_sqlite_schema()

    def get_connection(self, force_pg: bool = False):
        """Returns PostgreSQL connection or SQLite connection if fallback enabled."""
        if self.use_sqlite_fallback and not force_pg:
            os.makedirs(os.path.dirname(self.sqlite_db_path), exist_ok=True)
            conn = sqlite3.connect(self.sqlite_db_path)
            conn.row_factory = sqlite3.Row
            return conn

        if not self.db_url:
            raise ValueError("NEON_DATABASE_URL environment variable is not configured.")

        clean_url = self.db_url.replace("&channel_binding=require", "").replace("?channel_binding=require&", "?").replace("?channel_binding=require", "")
        
        # Try to parse endpoint ID to bypass SNI issues (common with psycopg2/OpenSSL on Windows and Docker)
        endpoint_id = None
        try:
            from urllib.parse import urlparse
            parsed = urlparse(clean_url)
            host = parsed.hostname
            if host and host.endswith(".neon.tech"):
                prefix = host.split(".")[0]
                endpoint_id = prefix.split("-pooler")[0]
        except Exception as pe:
            logger.warning("Could not extract Neon endpoint ID for SNI bypass: %s", pe)

        urls_to_try = []
        base_urls = [clean_url]
        if "-pooler." in clean_url:
            base_urls.append(clean_url.replace("-pooler.", "."))

        for bu in base_urls:
            # Try with options parameter first if endpoint_id is found
            if endpoint_id and "options=endpoint" not in bu:
                sep = "&" if "?" in bu else "?"
                urls_to_try.append(f"{bu}{sep}options=endpoint%3D{endpoint_id}")
            urls_to_try.append(bu)

        last_error = None
        for target_url in urls_to_try:
            # Append connect_timeout=3 parameter to prevent long network hangs
            sep = "&" if "?" in target_url else "?"
            timed_url = f"{target_url}{sep}connect_timeout=3"
            for attempt in range(1, 2):
                try:
                    if USE_PSYCOPG3:
                        return psycopg.connect(timed_url, autocommit=False)
                    elif USE_PSYCOPG3 is False:
                        return psycopg2.connect(timed_url)
                except Exception as e:
                    last_error = e
                    # If it's a network timeout, raise it immediately to trigger fallback fast
                    err_msg = str(e).lower()
                    if "timeout" in err_msg or "timed out" in err_msg or "expired" in err_msg:
                        raise e

        raise last_error or RuntimeError("PostgreSQL connection failed.")

    def _init_sqlite_schema(self):
        """Initializes SQLite schema for fallback storage."""
        os.makedirs(os.path.dirname(self.sqlite_db_path), exist_ok=True)
        conn = sqlite3.connect(self.sqlite_db_path)
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS insurance_docs (
                    id TEXT PRIMARY KEY,
                    policy_id TEXT NOT NULL,
                    policy_name TEXT NOT NULL,
                    is_preloaded INTEGER DEFAULT 0,
                    user_session_id TEXT DEFAULT 'global',
                    content TEXT NOT NULL,
                    metadata TEXT,
                    embedding TEXT
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    age INTEGER,
                    family_members INTEGER,
                    budget REAL,
                    pre_existing_conditions TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
            """)
        conn.close()

    def init_schema(self, schema_file_path: Optional[str] = None):
        """Initializes database schema (Neon Postgres or SQLite fallback)."""
        if self.use_sqlite_fallback:
            self._init_sqlite_schema()
            return

        if not schema_file_path:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            schema_file_path = os.path.join(base_dir, "schema.sql")

        with open(schema_file_path, "r", encoding="utf-8") as f:
            sql_script = f.read()

        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(sql_script)
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error("Failed to execute PostgreSQL schema.sql: %s", e)
            raise e
        finally:
            conn.close()

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not self.embeddings:
            raise RuntimeError("Embeddings model is not initialized. Check GEMINI_API_KEY.")
        return self.embeddings.embed_documents(texts)

    def generate_query_embedding(self, query: str) -> List[float]:
        if not self.embeddings:
            raise RuntimeError("Embeddings model is not initialized. Check GEMINI_API_KEY.")
        return self.embeddings.embed_query(query)

    def insert_documents(
        self,
        docs: List[Dict[str, Any]],
        policy_id: str,
        policy_name: str,
        is_preloaded: bool = False,
        user_session_id: str = "global"
    ) -> int:
        if not docs:
            return 0

        texts = [doc["content"] for doc in docs]
        embeddings = self.generate_embeddings(texts)

        conn = self.get_connection()
        inserted_count = 0
        try:
            if self.use_sqlite_fallback:
                import uuid
                with conn:
                    for doc, vector in zip(docs, embeddings):
                        meta_json = json.dumps(doc.get("metadata", {}))
                        vec_json = json.dumps(vector)
                        doc_id = str(uuid.uuid4())
                        conn.execute(
                            """
                            INSERT INTO insurance_docs 
                            (id, policy_id, policy_name, is_preloaded, user_session_id, content, metadata, embedding)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                            """,
                            (doc_id, policy_id, policy_name, 1 if is_preloaded else 0, user_session_id, doc["content"], meta_json, vec_json)
                        )
                        inserted_count += 1
            else:
                with conn.cursor() as cur:
                    insert_query = """
                    INSERT INTO insurance_docs 
                    (policy_id, policy_name, is_preloaded, user_session_id, content, metadata, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s::vector);
                    """
                    for doc, vector in zip(docs, embeddings):
                        metadata_json = json.dumps(doc.get("metadata", {}))
                        cur.execute(
                            insert_query,
                            (policy_id, policy_name, is_preloaded, user_session_id, doc["content"], metadata_json, vector)
                        )
                        inserted_count += 1
                conn.commit()
        except Exception as e:
            if not self.use_sqlite_fallback:
                conn.rollback()
            logger.error("Error inserting documents: %s", e)
            raise e
        finally:
            conn.close()

        return inserted_count

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def hybrid_search(
        self,
        query: str,
        policy_id: Optional[str] = None,
        user_session_id: Optional[str] = None,
        top_k: int = 10,
        alpha: float = 0.5
    ) -> List[Dict[str, Any]]:
        query_vec = self.generate_query_embedding(query)

        if self.use_sqlite_fallback:
            conn = self.get_connection()
            query_sql = "SELECT id, policy_id, policy_name, content, metadata, embedding FROM insurance_docs"
            clauses = []
            params = []

            if policy_id:
                clauses.append("policy_id = ?")
                params.append(policy_id)

            if user_session_id:
                clauses.append("(user_session_id = ? OR is_preloaded = 1)")
                params.append(user_session_id)

            if clauses:
                query_sql += " WHERE " + " AND ".join(clauses)

            cur = conn.cursor()
            cur.execute(query_sql, params)
            rows = cur.fetchall()
            conn.close()

            results = []
            query_terms = [t.lower() for t in query.split()]

            for row in rows:
                meta = json.loads(row["metadata"]) if row["metadata"] else {}
                vec = json.loads(row["embedding"]) if row["embedding"] else []

                dense_score = self._cosine_similarity(query_vec, vec) if vec else 0.0
                
                # Simple BM25 / Term overlap score
                content_lower = row["content"].lower()
                matches = sum(1 for term in query_terms if term in content_lower)
                bm25_score = matches / max(len(query_terms), 1)

                hybrid_score = alpha * dense_score + (1 - alpha) * bm25_score

                results.append({
                    "id": row["id"],
                    "policy_id": row["policy_id"],
                    "policy_name": row["policy_name"],
                    "content": row["content"],
                    "metadata": meta,
                    "dense_score": dense_score,
                    "bm25_score": bm25_score,
                    "hybrid_score": hybrid_score
                })

            results.sort(key=lambda x: x["hybrid_score"], reverse=True)
            return results[:top_k]

        # PostgreSQL hybrid search execution
        where_clauses = []
        params = []

        if policy_id:
            where_clauses.append("policy_id = %s")
            params.append(policy_id)

        if user_session_id:
            where_clauses.append("(user_session_id = %s OR is_preloaded = TRUE)")
            params.append(user_session_id)

        where_sql = ""
        if where_clauses:
            where_sql = "WHERE " + " AND ".join(where_clauses)

        sql = f"""
        WITH dense_search AS (
            SELECT 
                id, policy_id, policy_name, content, metadata,
                1 - (embedding <=> %s::vector) AS dense_score
            FROM insurance_docs
            {where_sql}
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        ),
        bm25_search AS (
            SELECT 
                id, policy_id, policy_name, content, metadata,
                ts_rank_cd(tsv, plainto_tsquery('english', %s)) AS bm25_score
            FROM insurance_docs
            {where_sql}
            ORDER BY bm25_score DESC
            LIMIT %s
        )
        SELECT 
            COALESCE(d.id, b.id) AS id,
            COALESCE(d.policy_id, b.policy_id) AS policy_id,
            COALESCE(d.policy_name, b.policy_name) AS policy_name,
            COALESCE(d.content, b.content) AS content,
            COALESCE(d.metadata, b.metadata) AS metadata,
            COALESCE(d.dense_score, 0) AS dense_score,
            COALESCE(b.bm25_score, 0) AS bm25_score,
            (%s * COALESCE(d.dense_score, 0) + (1 - %s) * COALESCE(b.bm25_score, 0)) AS hybrid_score
        FROM dense_search d
        FULL OUTER JOIN bm25_search b ON d.id = b.id
        ORDER BY hybrid_score DESC
        LIMIT %s;
        """

        full_params = [query_vec] + params + [query_vec, top_k] + [query] + params + [top_k] + [alpha, alpha, top_k]

        results = []
        conn = self.get_connection()
        try:
            cursor_kwargs = {"row_factory": dict_row} if USE_PSYCOPG3 else {"cursor_factory": RealDictCursor}
            with conn.cursor(**cursor_kwargs) as cur:
                cur.execute(sql, full_params)
                rows = cur.fetchall()
                for row in rows:
                    results.append(dict(row))
        except Exception as e:
            logger.error("Error executing hybrid_search query: %s", e)
            raise e
        finally:
            conn.close()

        return results

    def get_all_policies(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        policies = []
        try:
            if self.use_sqlite_fallback:
                cur = conn.cursor()
                cur.execute("SELECT DISTINCT policy_id, policy_name, is_preloaded FROM insurance_docs ORDER BY policy_name ASC;")
                rows = cur.fetchall()
                for row in rows:
                    policies.append({
                        "policy_id": row["policy_id"],
                        "policy_name": row["policy_name"],
                        "is_preloaded": bool(row["is_preloaded"])
                    })
            else:
                cursor_kwargs = {"row_factory": dict_row} if USE_PSYCOPG3 else {"cursor_factory": RealDictCursor}
                with conn.cursor(**cursor_kwargs) as cur:
                    cur.execute("""
                        SELECT DISTINCT policy_id, policy_name, is_preloaded 
                        FROM insurance_docs 
                        ORDER BY policy_name ASC;
                    """)
                    rows = cur.fetchall()
                    for row in rows:
                        policies.append(dict(row))
        except Exception as e:
            logger.error("Error fetching policies: %s", e)
        finally:
            conn.close()
        return policies

    def register_user(
        self,
        username: str,
        password: str,
        age: int,
        family_members: int,
        budget: float,
        pre_existing_conditions: str
    ) -> bool:
        """Registers a new user and creates their profile."""
        password_hash = hash_password(password)
        conn = self.get_connection()
        try:
            if self.use_sqlite_fallback:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO users (id, username, password_hash, age, family_members, budget, pre_existing_conditions)
                        VALUES (?, ?, ?, ?, ?, ?, ?);
                        """,
                        (str(uuid.uuid4()), username, password_hash, age, family_members, budget, pre_existing_conditions)
                    )
            else:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO users (username, password_hash, age, family_members, budget, pre_existing_conditions)
                        VALUES (%s, %s, %s, %s, %s, %s);
                        """,
                        (username, password_hash, age, family_members, budget, pre_existing_conditions)
                    )
                conn.commit()
            return True
        except Exception as e:
            if not self.use_sqlite_fallback:
                conn.rollback()
            logger.error("Error registering user %s: %s", username, e)
            return False
        finally:
            conn.close()

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticates a user and returns their profile details if successful."""
        conn = self.get_connection()
        try:
            if self.use_sqlite_fallback:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id, username, password_hash, age, family_members, budget, pre_existing_conditions FROM users WHERE username = ?;",
                    (username,)
                )
                row = cur.fetchone()
                if row and verify_password(password, row["password_hash"]):
                    return {
                        "id": row["id"],
                        "username": row["username"],
                        "age": row["age"],
                        "family_members": row["family_members"],
                        "budget": row["budget"],
                        "pre_existing_conditions": row["pre_existing_conditions"]
                    }
            else:
                cursor_kwargs = {"row_factory": dict_row} if USE_PSYCOPG3 else {"cursor_factory": RealDictCursor}
                with conn.cursor(**cursor_kwargs) as cur:
                    cur.execute(
                        "SELECT id, username, password_hash, age, family_members, budget, pre_existing_conditions FROM users WHERE username = %s;",
                        (username,)
                    )
                    row = cur.fetchone()
                    if row and verify_password(password, row["password_hash"]):
                        return {
                            "id": str(row["id"]),
                            "username": row["username"],
                            "age": row["age"],
                            "family_members": row["family_members"],
                            "budget": float(row["budget"]) if row["budget"] is not None else 0.0,
                            "pre_existing_conditions": row["pre_existing_conditions"]
                        }
        except Exception as e:
            logger.error("Error authenticating user %s: %s", username, e)
        finally:
            conn.close()
        return None

    def update_user_profile(
        self,
        username: str,
        age: int,
        family_members: int,
        budget: float,
        pre_existing_conditions: str
    ) -> bool:
        """Updates user demographic profile."""
        conn = self.get_connection()
        try:
            if self.use_sqlite_fallback:
                with conn:
                    conn.execute(
                        """
                        UPDATE users 
                        SET age = ?, family_members = ?, budget = ?, pre_existing_conditions = ?
                        WHERE username = ?;
                        """,
                        (age, family_members, budget, pre_existing_conditions, username)
                    )
            else:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE users 
                        SET age = %s, family_members = %s, budget = %s, pre_existing_conditions = %s
                        WHERE username = %s;
                        """,
                        (age, family_members, budget, pre_existing_conditions, username)
                    )
                conn.commit()
            return True
        except Exception as e:
            if not self.use_sqlite_fallback:
                conn.rollback()
            logger.error("Error updating profile for user %s: %s", username, e)
            return False
        finally:
            conn.close()

    def get_policy_content(self, policy_id: str) -> str:
        """Fetches all text content chunks for a specific policy concatenated."""
        conn = self.get_connection()
        try:
            if self.use_sqlite_fallback:
                cur = conn.cursor()
                cur.execute("SELECT content FROM insurance_docs WHERE policy_id = ? ORDER BY id ASC;", (policy_id,))
                rows = cur.fetchall()
                return "\n\n".join([row["content"] for row in rows])
            else:
                cursor_kwargs = {"row_factory": dict_row} if USE_PSYCOPG3 else {"cursor_factory": RealDictCursor}
                with conn.cursor(**cursor_kwargs) as cur:
                    cur.execute("SELECT content FROM insurance_docs WHERE policy_id = %s ORDER BY id ASC;", (policy_id,))
                    rows = cur.fetchall()
                    content_list = []
                    for row in rows:
                        if hasattr(row, "keys") or isinstance(row, dict) or isinstance(row, sqlite3.Row):
                            content_list.append(row["content"])
                        elif isinstance(row, tuple) or isinstance(row, list):
                            content_list.append(row[0])
                        else:
                            content_list.append(str(row))
                    return "\n\n".join(content_list)
        except Exception as e:
            logger.error("Error fetching policy content for %s: %s", policy_id, e)
            return ""
        finally:
            conn.close()
