import os
import logging
from typing import List, Dict, Any, Generator, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from src.chains.prompts import SYSTEM_QA_PROMPT, CONDENSE_QUESTION_PROMPT
from src.db.redis_client import RedisManager

logger = logging.getLogger(__name__)

def _extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = []
        for part in content:
            if isinstance(part, dict) and "text" in part:
                text_parts.append(part["text"])
            elif isinstance(part, str):
                text_parts.append(part)
        return "".join(text_parts)
    return str(content)

def format_messages(messages: List[Any]) -> str:
    if not messages:
        return "No previous conversation history."
    formatted = []
    for msg in messages:
        msg_type = getattr(msg, "type", "human")
        role = "User" if msg_type == "human" else "Assistant"
        formatted.append(f"{role}: {msg.content}")
    return "\n".join(formatted)

class RAGGenerator:
    """
    RAG Generator Layer powered by Gemini 1.5 Flash.
    Formats retrieved context chunks, executes LLM generation, streams response tokens, and handles caching.
    """
    def __init__(self, api_key: Optional[str] = None, redis_manager: Optional[RedisManager] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.redis_manager = redis_manager or RedisManager()
        
        self.llm = None
        if self.api_key:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-3.5-flash-lite",
                    google_api_key=self.api_key,
                    temperature=0.2,
                    streaming=True,
                    max_output_tokens=300
                )
            except Exception as e:
                logger.error("Failed to initialize ChatGoogleGenerativeAI: %s", e)

    def condense_question(self, query: str, session_id: str) -> str:
        """Uses conversation history to rewrite the question into a standalone query."""
        if not self.llm:
            return query

        chat_history_msgs = self.redis_manager.get_chat_history(session_id)
        if not chat_history_msgs:
            return query

        history_str = format_messages(chat_history_msgs)
        prompt_text = CONDENSE_QUESTION_PROMPT.format(chat_history=history_str, question=query)

        try:
            response_msg = self.llm.invoke(prompt_text)
            condensed = _extract_text(response_msg.content).strip()
            if "STANDALONE QUESTION:" in condensed:
                condensed = condensed.split("STANDALONE QUESTION:")[-1].strip()
            logger.info("Original query: '%s' -> Condensed: '%s'", query, condensed)
            return condensed if condensed else query
        except Exception as e:
            logger.error("Failed to condense query: %s. Using original query.", e)
            return query

    @staticmethod
    def format_context_chunks(chunks: List[Dict[str, Any]]) -> str:
        """Formats retrieved chunks into clean grounded context string with page citations."""
        if not chunks:
            return "No relevant policy documents found."

        formatted_pieces = []
        for idx, chunk in enumerate(chunks, 1):
            meta = chunk.get("metadata", {})
            policy_name = chunk.get("policy_name") or meta.get("policy_name", "Unknown Policy")
            page = meta.get("page", 1)
            content = chunk.get("content", "").strip()

            piece = f"--- Chunk {idx} [Policy: {policy_name}, Page {page}] ---\n{content}"
            formatted_pieces.append(piece)

        return "\n\n".join(formatted_pieces)

    def generate_response(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        session_id: str = "default_session",
        user_profile: str = "None"
    ) -> str:
        """Generates complete RAG response synchronously with caching."""
        cache_query = f"{query}|profile:{user_profile}"
        # Check cache
        cached = self.redis_manager.get_cached_response(cache_query)
        if cached:
            logger.info("Serving response from Redis cache.")
            return cached

        if not self.llm:
            raise RuntimeError("Gemini LLM is not initialized. Check GEMINI_API_KEY.")

        context_str = self.format_context_chunks(chunks)
        chat_history_msgs = self.redis_manager.get_chat_history(session_id)
        history_str = format_messages(chat_history_msgs)
        prompt_text = SYSTEM_QA_PROMPT.format(
            context=context_str,
            chat_history=history_str,
            question=query,
            user_profile=user_profile
        )

        response_msg = self.llm.invoke(prompt_text)
        response_text = _extract_text(response_msg.content)

        # Save to Redis cache & history
        self.redis_manager.set_cached_response(cache_query, response_text)
        self.redis_manager.add_user_message(session_id, query)
        self.redis_manager.add_ai_message(session_id, response_text)

        return response_text

    def stream_response(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        session_id: str = "default_session",
        user_profile: str = "None"
    ) -> Generator[str, None, None]:
        """Streams response tokens for Streamlit UI real-time rendering."""
        cache_query = f"{query}|profile:{user_profile}"
        # Check cache
        cached = self.redis_manager.get_cached_response(cache_query)
        if cached:
            yield cached
            return

        if not self.llm:
            yield "Error: Gemini LLM is not initialized. Please configure GEMINI_API_KEY."
            return

        context_str = self.format_context_chunks(chunks)
        chat_history_msgs = self.redis_manager.get_chat_history(session_id)
        history_str = format_messages(chat_history_msgs)
        prompt_text = SYSTEM_QA_PROMPT.format(
            context=context_str,
            chat_history=history_str,
            question=query,
            user_profile=user_profile
        )

        full_response = ""
        try:
            for chunk in self.llm.stream(prompt_text):
                token_str = _extract_text(chunk.content)
                if token_str:
                    full_response += token_str
                    yield token_str
        except Exception as e:
            logger.error("Error streaming LLM response: %s", e)
            yield f"\n[Generation Error: {e}]"

        if full_response:
            self.redis_manager.set_cached_response(cache_query, full_response)
            self.redis_manager.add_user_message(session_id, query)
            self.redis_manager.add_ai_message(session_id, full_response)
