import os
import logging
from typing import List, Dict, Any, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from src.chains.prompts import SYSTEM_COMPARISON_PROMPT
from src.chains.generator import RAGGenerator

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

class ComparisonChain:
    """
    Builds a side-by-side policy comparison matrix comparing 2 insurance policies.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.llm = None
        if self.api_key:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-3.5-flash-lite",
                    google_api_key=self.api_key,
                    temperature=0.2,
                    max_output_tokens=450
                )
            except Exception as e:
                logger.error("Failed to initialize Gemini LLM for ComparisonChain: %s", e)

    def compare_policies(
        self,
        policy_a_name: str,
        policy_a_chunks: List[Dict[str, Any]],
        policy_b_name: str,
        policy_b_chunks: List[Dict[str, Any]]
    ) -> str:
        """Generates markdown comparison matrix comparing two policies."""
        if not self.llm:
            return "Error: Gemini API key is missing or model not initialized."

        context_a = RAGGenerator.format_context_chunks(policy_a_chunks)
        context_b = RAGGenerator.format_context_chunks(policy_b_chunks)

        prompt = SYSTEM_COMPARISON_PROMPT.format(
            policy_a_name=policy_a_name,
            policy_a_context=context_a,
            policy_b_name=policy_b_name,
            policy_b_context=context_b
        )

        try:
            response = self.llm.invoke(prompt)
            return _extract_text(response.content)
        except Exception as e:
            logger.error("Error generating policy comparison matrix: %s", e)
            return f"Failed to generate comparison matrix due to error: {e}"
