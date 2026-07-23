import os
import logging
from typing import List, Dict, Any, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from src.chains.prompts import SYSTEM_ELI5_PROMPT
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

class ELI5Summarizer:
    """
    Summarizes policy documents into plain, simple English (Explain Like I'm 5).
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.llm = None
        if self.api_key:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-3.5-flash-lite",
                    google_api_key=self.api_key,
                    temperature=0.3,
                    max_output_tokens=350
                )
            except Exception as e:
                logger.error("Failed to initialize Gemini for ELI5Summarizer: %s", e)

    def summarize(self, policy_name: str, chunks: List[Dict[str, Any]]) -> str:
        """Generates plain-English policy breakdown."""
        if not self.llm:
            return "Error: Gemini API key is missing or model not initialized."

        context_str = RAGGenerator.format_context_chunks(chunks)
        prompt = SYSTEM_ELI5_PROMPT.format(context=context_str, policy_name=policy_name)

        try:
            response = self.llm.invoke(prompt)
            return _extract_text(response.content)
        except Exception as e:
            logger.error("Error generating ELI5 summary: %s", e)
            return f"Failed to generate ELI5 summary due to error: {e}"
