from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.query_engine import QueryEngine
from api.routes.ingestion import document_data_store


router = APIRouter()


class QueryRequest(BaseModel):
    question: str
    connection_string: str
    openai_api_key: str | None = None


@router.post("")
def run_query(request: QueryRequest):
    if not request.question:
        raise HTTPException(status_code=400, detail="Question is required")
    try:
        lowered = request.question.lower()
        doc_keywords = ['resume', 'skills', 'experience', 'performance review', 'contract', 'who is']

        # Force document route if question looks document-related
        if any(k in lowered for k in doc_keywords):
            if (not document_data_store.get("index") or not document_data_store.get("vector_store")):
                raise HTTPException(status_code=400, detail="No documents indexed yet. Please upload documents first.")
            engine = QueryEngine(request.connection_string, openai_api_key=request.openai_api_key)
            if request.openai_api_key:
                chunks = engine._search_documents(request.question, top_k=5)
                try:
                    answer = engine._answer_from_documents(request.question, chunks)
                    if answer == "OpenAI client is not configured.":
                        top1 = chunks[:1]
                        return {"query_type": "document", "data": top1, "error": None, "cache_hit": False}
                    return {"query_type": "document_qa", "data": [{"answer": answer}], "error": None, "cache_hit": False}
                except Exception:
                    top1 = chunks[:1]
                    return {"query_type": "document", "data": top1, "error": None, "cache_hit": False}
            else:
                chunks = engine._search_documents(request.question, top_k=1)
                return {"query_type": "document", "data": chunks[:1], "error": None, "cache_hit": False}

        # If the question is document-related but no vectors exist, surface a helpful error
        if (not document_data_store.get("index") or not document_data_store.get("vector_store")):
            lowered = request.question.lower()
            if any(k in lowered for k in doc_keywords):
                raise HTTPException(status_code=400, detail="No documents indexed yet. Please upload documents first.")

        engine = QueryEngine(request.connection_string, openai_api_key=request.openai_api_key)
        result = engine.process_query(request.question)
        # If OpenAI path produced a generic failure message, provide guidance
        if result.get("query_type") == "document_qa" and result.get("data"):
            ans = result["data"][0].get("answer")
            if ans and "error generating an answer" in ans.lower():
                return {"query_type": "document", "data": engine._search_documents(request.question, top_k=3), "error": None, "cache_hit": result.get("cache_hit", False)}
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to process query.")