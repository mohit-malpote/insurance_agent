import os
import logging
from typing import List, Dict, Any, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from src.chains.prompts import SYSTEM_RECOMMENDER_PROMPT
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

class PolicyRecommenderChain:
    """
    Calculates policy compatibility score (%) based on user demographic profile and retrieved policy terms.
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
                logger.error("Failed to initialize Gemini LLM for PolicyRecommenderChain: %s", e)

    def recommend(
        self,
        age: int,
        family_members: int,
        budget: float,
        pre_existing_conditions: str,
        focus_goal: str,
        policy_chunks: List[Dict[str, Any]],
        interested_policies: str = "None"
    ) -> str:
        """Generates AI demographic recommendation and compatibility scoring."""
        if not self.llm:
            return "Error: Gemini API key is missing or model not initialized."

        context_str = RAGGenerator.format_context_chunks(policy_chunks)
        prompt = SYSTEM_RECOMMENDER_PROMPT.format(
            age=age,
            family_members=family_members,
            budget=f"{budget:,.2f}",
            pre_existing_conditions=pre_existing_conditions or "None",
            focus_goal=focus_goal,
            interested_policies=interested_policies or "None",
            context=context_str
        )

        try:
            response = self.llm.invoke(prompt)
            return _extract_text(response.content)
        except Exception as e:
            logger.error("Error generating policy recommendation: %s", e)
            return f"Failed to generate policy recommendation due to error: {e}"
