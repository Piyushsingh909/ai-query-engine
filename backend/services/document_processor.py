# backend/services/document_processor.py
import os
import docx
import pypdf
import faiss  # Import faiss
import numpy as np  # Import numpy
from sentence_transformers import SentenceTransformer

class DocumentProcessor:
    def __init__(self):
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        # Each instance will have its own vector store in memory
        self.vector_store = {
            "vectors": [],
            "chunks": [],
            "doc_names": []
        }
        self.index = None  # This will hold our FAISS index

    def _extract_text_from_pdf(self, file_path: str) -> str:
        with open(file_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            text = "".join(page.extract_text() for page in reader.pages)
        return text

    def _extract_text_from_docx(self, file_path: str) -> str:
        doc = docx.Document(file_path)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text

    def _extract_text_from_txt(self, file_path: str) -> str:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    def dynamic_chunking(self, content: str) -> list:
        return [chunk for chunk in content.split('\n\n') if chunk.strip()]

    def process_documents(self, file_paths: list) -> dict:
        """
        Processes documents, generates embeddings, creates a searchable index,
        and returns all the data.
        """
        for file_path in file_paths:
            doc_name = os.path.basename(file_path)
            file_ext = os.path.splitext(doc_name)[1].lower()

            text_content = ""
            if file_ext == '.pdf':
                text_content = self._extract_text_from_pdf(file_path)
            elif file_ext == '.docx':
                text_content = self._extract_text_from_docx(file_path)
            elif file_ext == '.txt':
                text_content = self._extract_text_from_txt(file_path)
            else:
                continue

            chunks = self.dynamic_chunking(text_content)
            if not chunks:
                continue

            embeddings = self.embedding_model.encode(chunks)

            # Store results in the instance's vector_store
            self.vector_store["vectors"].extend(embeddings)
            self.vector_store["chunks"].extend(chunks)
            self.vector_store["doc_names"].extend([doc_name] * len(chunks))

        # --- NEW: Create a FAISS index for fast searching ---
        if self.vector_store["vectors"]:
            vectors = np.array(self.vector_store["vectors"]).astype('float32')
            # Get the dimension of the vectors (e.g., 384 for all-MiniLM-L6-v2)
            d = vectors.shape[1]
            self.index = faiss.IndexFlatL2(d)
            self.index.add(vectors)
            print(f"FAISS index created with {self.index.ntotal} vectors.")

        # --- NEW: Return the store and the index ---
        return {
            "status": "success",
            "total_chunks": len(self.vector_store["chunks"]),
            "vector_store": self.vector_store,
            "index": self.index
        }