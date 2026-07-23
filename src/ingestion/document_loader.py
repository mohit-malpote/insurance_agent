import os
import logging
from typing import List, Dict, Any, Optional
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

class DocumentLoader:
    """
    Loads PDF or Text insurance policy files and tags metadata (policy_id, policy_name, page, section).
    """
    def __init__(self, file_path: str, policy_id: Optional[str] = None, policy_name: Optional[str] = None):
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        
        # Default policy_id and policy_name from file name if not provided
        base_name = os.path.splitext(self.file_name)[0]
        self.policy_id = policy_id or base_name.lower().replace(" ", "_")
        self.policy_name = policy_name or base_name.replace("_", " ").title()

    def load(self) -> List[Document]:
        """Loads document and returns list of LangChain Document objects with rich metadata."""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"File not found: {self.file_path}")

        documents: List[Document] = []
        ext = os.path.splitext(self.file_path)[1].lower()

        try:
            if ext == ".pdf":
                loader = PyPDFLoader(self.file_path)
                documents = loader.load()
            elif ext in [".txt", ".md"]:
                loader = TextLoader(self.file_path, encoding="utf-8")
                documents = loader.load()
            else:
                raise ValueError(f"Unsupported file format: {ext}")
        except Exception as e:
            logger.error("Failed to load file %s: %s", self.file_path, e)
            raise e

        # Enrich metadata for each page/document chunk
        for idx, doc in enumerate(documents):
            doc.metadata["policy_id"] = self.policy_id
            doc.metadata["policy_name"] = self.policy_name
            doc.metadata["file_name"] = self.file_name
            if "page" not in doc.metadata:
                doc.metadata["page"] = idx + 1
            else:
                doc.metadata["page"] = doc.metadata["page"] + 1

        logger.info("Loaded %d pages/documents from %s", len(documents), self.file_name)
        return documents
