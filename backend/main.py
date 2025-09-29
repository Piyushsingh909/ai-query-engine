# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import ingestion, query

app = FastAPI()

# This block is crucial for fixing CORS errors
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows your frontend (and others) to connect
    allow_credentials=True,
    allow_methods=["*"], # Allows all HTTP methods
    allow_headers=["*"], # Allows all headers
)

app.include_router(ingestion.router, prefix="/api")
app.include_router(query.router, prefix="/api/query")

@app.get("/")
def read_root():
    return {"message": "AI Query Engine API is running!"}