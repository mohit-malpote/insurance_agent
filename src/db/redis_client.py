import os
import time
import logging
import redis
import hashlib
from typing import Optional, Tuple, Dict, Any, List
from langchain_community.chat_message_histories import RedisChatMessageHistory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

logger = logging.getLogger(__name__)

class RedisManager:
    """
    Manages Redis connection for:
    1. Rate Limiting (Sliding-window IP based counter)
    2. Semantic / Exact Response Caching
    3. Session Chat Message History
    """
    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._client: Optional[redis.Redis] = None
        self._is_available = False
        self._in_memory_cache: Dict[str, str] = {}
        self._in_memory_history: Dict[str, List[BaseMessage]] = {}
        self._in_memory_rate_limit: Dict[str, List[float]] = {}
        self._connect()

    def _connect(self):
        try:
            self._client = redis.Redis.from_url(
                self.redis_url, 
                socket_timeout=3, 
                socket_connect_timeout=3, 
                decode_responses=True
            )
            self._client.ping()
            self._is_available = True
            logger.info("Successfully connected to Redis at %s", self.redis_url)
        except Exception as e:
            self._is_available = False
            self._client = None
            logger.warning("Redis not available (%s). Falling back to in-memory mode.", e)

    @property
    def is_available(self) -> bool:
        if self._client and not self._is_available:
            try:
                self._client.ping()
                self._is_available = True
            except Exception:
                self._is_available = False
        return self._is_available

    def check_rate_limit(self, user_id_or_ip: str, limit: int = 15, window: int = 60) -> Tuple[bool, int, int]:
        """
        Rate limiter using sliding window algorithm.
        Returns: (is_allowed: bool, current_count: int, ttl_seconds: int)
        """
        now = time.time()
        key = f"rate_limit:{user_id_or_ip}"

        if self.is_available and self._client:
            try:
                pipe = self._client.pipeline()
                # Remove timestamps older than window
                pipe.zremrangebyscore(key, 0, now - window)
                # Count remaining timestamps
                pipe.zcard(key)
                # Add current timestamp
                pipe.zadd(key, {str(now): now})
                # Set TTL on key
                pipe.expire(key, window)
                results = pipe.execute()

                current_count = results[1] + 1  # count after adding
                is_allowed = current_count <= limit
                ttl = window
                return is_allowed, current_count, ttl
            except Exception as e:
                logger.error("Error checking rate limit in Redis: %s", e)

        # In-memory fallback
        timestamps = self._in_memory_rate_limit.get(user_id_or_ip, [])
        timestamps = [t for t in timestamps if t > now - window]
        timestamps.append(now)
        self._in_memory_rate_limit[user_id_or_ip] = timestamps
        current_count = len(timestamps)
        is_allowed = current_count <= limit
        return is_allowed, current_count, window

    def get_cached_response(self, prompt: str) -> Optional[str]:
        """Retrieve cached response for exact prompt match or semantic key."""
        prompt_hash = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
        key = f"cache:prompt:{prompt_hash}"
        if self.is_available and self._client:
            try:
                return self._client.get(key)
            except Exception as e:
                logger.error("Error reading cache from Redis: %s", e)
        return self._in_memory_cache.get(key)

    def set_cached_response(self, prompt: str, response: str, ttl: int = 3600):
        """Store prompt response in cache with specified TTL (default 1 hour)."""
        prompt_hash = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
        key = f"cache:prompt:{prompt_hash}"
        if self.is_available and self._client:
            try:
                self._client.setex(key, ttl, response)
                return
            except Exception as e:
                logger.error("Error setting cache in Redis: %s", e)
        self._in_memory_cache[key] = response

    def get_policy_summary(self, policy_id: str) -> Optional[str]:
        """Retrieve cached ELI5 summary for a policy."""
        key = f"cache:summary:{policy_id}"
        if self.is_available and self._client:
            try:
                return self._client.get(key)
            except Exception as e:
                logger.error("Error reading policy summary from Redis: %s", e)
        return self._in_memory_cache.get(key)

    def set_policy_summary(self, policy_id: str, summary: str):
        """Store cached ELI5 summary for a policy permanently (no TTL)."""
        key = f"cache:summary:{policy_id}"
        if self.is_available and self._client:
            try:
                self._client.set(key, summary)
                return
            except Exception as e:
                logger.error("Error setting policy summary in Redis: %s", e)
        self._in_memory_cache[key] = summary

    def get_policy_comparison(self, policy_a_id: str, policy_b_id: str) -> Optional[str]:
        """Retrieve cached comparison matrix for two policies."""
        sorted_ids = sorted([policy_a_id, policy_b_id])
        key = f"cache:comparison:{sorted_ids[0]}:{sorted_ids[1]}"
        if self.is_available and self._client:
            try:
                return self._client.get(key)
            except Exception as e:
                logger.error("Error reading policy comparison from Redis: %s", e)
        return self._in_memory_cache.get(key)

    def set_policy_comparison(self, policy_a_id: str, policy_b_id: str, comparison: str):
        """Store cached comparison matrix for two policies permanently (no TTL)."""
        sorted_ids = sorted([policy_a_id, policy_b_id])
        key = f"cache:comparison:{sorted_ids[0]}:{sorted_ids[1]}"
        if self.is_available and self._client:
            try:
                self._client.set(key, comparison)
                return
            except Exception as e:
                logger.error("Error setting policy comparison in Redis: %s", e)
        self._in_memory_cache[key] = comparison

    def get_chat_history(self, session_id: str) -> List[BaseMessage]:
        """Fetch chat history messages for a session."""
        if self.is_available:
            try:
                redis_history = RedisChatMessageHistory(session_id=session_id, url=self.redis_url)
                return redis_history.messages
            except Exception as e:
                logger.error("Error fetching RedisChatMessageHistory: %s", e)
        return self._in_memory_history.get(session_id, [])

    def add_user_message(self, session_id: str, message_content: str):
        """Add user message to history."""
        if self.is_available:
            try:
                redis_history = RedisChatMessageHistory(session_id=session_id, url=self.redis_url)
                redis_history.add_user_message(message_content)
                return
            except Exception as e:
                logger.error("Error adding user message to RedisChatMessageHistory: %s", e)
        
        history = self._in_memory_history.get(session_id, [])
        history.append(HumanMessage(content=message_content))
        self._in_memory_history[session_id] = history

    def add_ai_message(self, session_id: str, message_content: str):
        """Add AI response message to history."""
        if self.is_available:
            try:
                redis_history = RedisChatMessageHistory(session_id=session_id, url=self.redis_url)
                redis_history.add_ai_message(message_content)
                return
            except Exception as e:
                logger.error("Error adding AI message to RedisChatMessageHistory: %s", e)
        
        history = self._in_memory_history.get(session_id, [])
        history.append(AIMessage(content=message_content))
        self._in_memory_history[session_id] = history

    def clear_session(self, session_id: str):
        """Clear conversation history for a session."""
        if self.is_available:
            try:
                redis_history = RedisChatMessageHistory(session_id=session_id, url=self.redis_url)
                redis_history.clear()
            except Exception as e:
                logger.error("Error clearing RedisChatMessageHistory: %s", e)
        self._in_memory_history.pop(session_id, None)
