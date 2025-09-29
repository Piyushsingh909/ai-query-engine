# backend/api/routes/ingestion.py
from fastapi import APIRouter, UploadFile
from pydantic import BaseModel
from typing import List
import shutil
import os
from services.schema_discovery import SchemaDiscovery
from services.document_processor import DocumentProcessor

router = APIRouter()

# --- NEW: In-memory storage for our processed document data ---
# This acts as a simple, temporary "database" for the vectors.
document_data_store = {
    "vector_store": None,
    "index": None
}

class DBConnectionRequest(BaseModel):
    connection_string: str

UPLOAD_DIRECTORY = "./temp_uploads"
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

@router.post("/connect-database")
async def connect_database(request: DBConnectionRequest):
    discovery_service = SchemaDiscovery()
    schema_info = discovery_service.analyze_database(request.connection_string)
    return schema_info

@router.post("/upload-documents")
async def upload_documents(files: List[UploadFile]):
    saved_file_paths = []
    for file in files:
        file_path = os.path.join(UPLOAD_DIRECTORY, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        saved_file_paths.append(file_path)

    doc_processor = DocumentProcessor()
    result = doc_processor.process_documents(saved_file_paths)

    # --- NEW: Store the processed data in our in-memory store ---
    document_data_store["vector_store"] = result.get("vector_store")
    document_data_store["index"] = result.get("index")

    for file_path in saved_file_paths:
        os.remove(file_path)

    # We only need to return the status and chunk count to the frontend.
    return {"status": result["status"], "total_chunks": result["total_chunks"]}