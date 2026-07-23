import logging
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

class DocumentChunker:
    """
    Splits documents into semantic chunks using RecursiveCharacterTextSplitter while maintaining metadata.
    """
    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 150):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", " Clause ", " Section ", ". ", " ", ""]
        )

    def split_documents(self, documents: List[Document]) -> List[Dict[str, Any]]:
        """
        Splits LangChain documents into chunk dictionaries formatted for vector storage:
        [{'content': str, 'metadata': dict}, ...]
        """
        chunks = self.text_splitter.split_documents(documents)
        formatted_chunks = []

        for idx, chunk in enumerate(chunks):
            meta = dict(chunk.metadata)
            meta["chunk_id"] = idx
            meta["chunk_size"] = len(chunk.page_content)
            
            formatted_chunks.append({
                "content": chunk.page_content.strip(),
                "metadata": meta
            })

        logger.info("Created %d chunks from %d input documents", len(formatted_chunks), len(documents))
        return formatted_chunks
