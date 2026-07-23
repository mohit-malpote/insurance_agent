import os
import sys
import logging
from typing import List, Dict, Any, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, BASE_DIR)

from src.chains.retriever import HybridRerankRetriever
from src.chains.generator import RAGGenerator

logger = logging.getLogger(__name__)

# Sample evaluation dataset questions & ground truth references
EVAL_DATASET = [
    {
        "inputs": {"question": "What is the room rent capping under Star Health Comprehensive Policy?"},
        "outputs": {"answer": "No capping on room rent. Single Private Air-Conditioned room is allowed for hospital stay."}
    },
    {
        "inputs": {"question": "How many days of post-hospitalization are covered under HDFC ERGO Optima Secure?"},
        "outputs": {"answer": "Post-hospitalization medical expenses are covered for 180 days (6 months)."}
    },
    {
        "inputs": {"question": "What is the pre-existing disease waiting period for Niva Bupa ReAssure 2.0?"},
        "outputs": {"answer": "Standard 36 months waiting period, reducible to 12 months with Smart Cut rider."}
    },
    {
        "inputs": {"question": "Does ICICI Lombard Complete Health require co-payment for senior citizens?"},
        "outputs": {"answer": "Zero co-payment across all age groups."}
    },
    {
        "inputs": {"question": "What is the air ambulance cover limit in Star Health Comprehensive?"},
        "outputs": {"answer": "Air Ambulance cover is up to INR 2,50,000 per policy year."}
    }
]

def run_langsmith_evaluation():
    """
    Creates LangSmith Dataset 'Insurance_Copilot_Eval_Set' and executes comparative evaluation.
    """
    api_key = os.getenv("LANGCHAIN_API_KEY")
    if not api_key:
        logger.warning("LANGCHAIN_API_KEY is not set. Skipping LangSmith remote dataset creation.")
        print("[LangSmith Eval] LANGCHAIN_API_KEY is not set. Set it in .env to run remote LangSmith benchmarking.")
        return

    try:
        from langsmith import Client
        from langsmith.evaluation import evaluate

        client = Client(api_key=api_key)
        dataset_name = "Insurance_Copilot_Eval_Set"

        # Check or create dataset
        if not client.has_dataset(dataset_name=dataset_name):
            logger.info("Creating dataset '%s' in LangSmith...", dataset_name)
            dataset = client.create_dataset(
                dataset_name=dataset_name,
                description="Evaluation benchmark for Insurance Copilot RAG System"
            )
            for example in EVAL_DATASET:
                client.create_example(
                    inputs=example["inputs"],
                    outputs=example["outputs"],
                    dataset_id=dataset.id
                )
        else:
            logger.info("Dataset '%s' already exists in LangSmith.", dataset_name)

        # Initialize Retriever and Generator
        retriever = HybridRerankRetriever()
        generator = RAGGenerator()

        # Define Target RAG Pipeline Function
        def target_rag_pipeline(inputs: dict) -> dict:
            question = inputs["question"]
            chunks = retriever.retrieve_and_rerank(query=question, top_k_initial=10, top_k_final=3)
            response = generator.generate_response(query=question, chunks=chunks)
            return {"output": response}

        # Define Custom Evaluators
        def correctness_evaluator(run, example) -> dict:
            prediction = run.outputs.get("output", "")
            expected = example.outputs.get("answer", "")

            # Basic overlap / keyword grounding score
            score = 1.0 if any(kw.lower() in prediction.lower() for kw in expected.split()[:4]) else 0.0
            return {"key": "correctness_score", "score": score}

        logger.info("Starting LangSmith evaluation run...")
        results = evaluate(
            target_rag_pipeline,
            data=dataset_name,
            evaluators=[correctness_evaluator],
            experiment_prefix="Advanced-RAG-Hybrid-Reranker"
        )
        logger.info("LangSmith evaluation complete!")
        print(f"[LangSmith Eval] Evaluation run complete! Check dashboard for experiment results.")
        return results

    except Exception as e:
        logger.error("Failed to execute LangSmith evaluation: %s", e)
        print(f"[LangSmith Eval] Error running evaluation: {e}")

if __name__ == "__main__":
    run_langsmith_evaluation()
