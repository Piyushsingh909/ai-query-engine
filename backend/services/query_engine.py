# backend/services/query_engine.py
from sqlalchemy import create_engine, text
from thefuzz import process
from .schema_discovery import SchemaDiscovery
import re
from sentence_transformers import SentenceTransformer
import numpy as np
from api.routes.ingestion import document_data_store
from functools import cache
import os
from typing import Optional
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

@cache
def process_query_cached(engine_instance, user_query):
    print(f"--- Running query (cache miss): {user_query} ---")
    return engine_instance._process_query_internal(user_query)

class QueryEngine:
    def __init__(self, connection_string: str, openai_api_key: Optional[str] = None):
        self.connection_string = connection_string
        self.engine = create_engine(connection_string)
        print("Discovering schema...")
        schema_info = SchemaDiscovery().analyze_database(connection_string)
        self.schema = schema_info.get('schema', {})
        self.all_columns = {col['name'] for table_cols in self.schema.values() for col in table_cols}
        self.table_map = {col['name']: table for table, table_cols in self.schema.items() for col in table_cols}
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self._openai_client = None
        print("Schema discovery complete.")

    def process_query(self, user_query: str) -> dict:
        initial_hits = process_query_cached.cache_info().hits
        result = process_query_cached(self, user_query)
        final_hits = process_query_cached.cache_info().hits
        cache_hit = final_hits > initial_hits
        result['cache_hit'] = cache_hit
        if cache_hit:
            print(f"--- Returning cached result for: {user_query} ---")
        return result

    def _process_query_internal(self, user_query: str):
        query_type = self._classify_query(user_query)
        sql_results = {}
        doc_results = []

        if query_type in ["sql", "hybrid"]:
            if self.openai_api_key:
                sql_results = self._execute_sql_from_query_llm(user_query)
            else:
                sql_results = self._execute_sql_from_query(user_query)

        if query_type in ["document", "hybrid"]:
            # For display when no OpenAI key, show fewer chunks
            doc_results = self._search_documents(user_query, top_k=1)
        
        if query_type == "hybrid":
            return {"query_type": "hybrid", "sql_data": sql_results.get("data"), "doc_data": doc_results, "error": sql_results.get("error")}
        elif query_type == "document":
            # If OpenAI key is available, synthesize an answer from top chunks
            if self.openai_api_key:
                rich_chunks = self._search_documents(user_query, top_k=5)
                try:
                    answer = self._answer_from_documents(user_query, rich_chunks)
                    # If the helper reported a configuration issue, fall back to chunks
                    if answer == "OpenAI client is not configured.":
                        return {"query_type": "document", "data": doc_results or rich_chunks, "error": None}
                    return {"query_type": "document_qa", "data": [{"answer": answer}], "error": None}
                except Exception:
                    # On any generation failure, fall back to returning the retrieved chunks
                    return {"query_type": "document", "data": doc_results or rich_chunks, "error": None}
            return {"query_type": "document", "data": doc_results, "error": None}
        else: # SQL
            return {"query_type": "sql_rule_based", **sql_results}

    def _execute_sql_from_query(self, user_query: str) -> dict:
        from_clause, select_clause, error = self._construct_sql(user_query)
        
        # --- THIS IS THE NEW SAFETY CHECK ---
        if error:
            return {"data": None, "error": error}
        
        sql_query = f"{select_clause} {from_clause};"
        print(f"Constructed SQL: {sql_query}")
        try:
            with self.engine.connect() as connection:
                result = connection.execute(text(sql_query))
                results_as_dict = [row._asdict() for row in result]
            return {"data": results_as_dict, "error": None}
        except Exception as e:
            return {"data": None, "error": f"Failed to execute SQL: {str(e)}"}

    def _search_documents(self, query_text: str, top_k=3) -> list:
        # ... (This function remains the same)
        if not document_data_store["index"] or not document_data_store["vector_store"]: return []
        query_embedding = self.embedding_model.encode([query_text]).astype('float32')
        D, I = document_data_store["index"].search(query_embedding, top_k)
        results = []
        store = document_data_store["vector_store"]
        seen = set()
        for i in I[0]:
            if i < len(store["chunks"]):
                if i in seen:
                    continue
                seen.add(i)
                results.append({ "source": store["doc_names"][i], "chunk": store["chunks"][i] })
        # Post-filter: prefer chunks that actually mention key terms from the query
        filtered = self._filter_chunks_by_query(results, query_text)
        return filtered or results

    def _get_openai_client(self):
        if not self.openai_api_key or OpenAI is None:
            return None
        if self._openai_client is None:
            self._openai_client = OpenAI(api_key=self.openai_api_key)
        return self._openai_client

    def _answer_from_documents(self, user_query: str, context_chunks: list) -> str:
        if not context_chunks:
            return "I'm sorry, I couldn't find any relevant information in the uploaded documents to answer your question."
        context_string = "\n\n".join([chunk['chunk'] for chunk in context_chunks])
        prompt = (
            "You are a helpful Q&A assistant that answers questions based strictly on the provided context. "
            "If the answer is not in the context, say you cannot find it.\n\n"
            f"Context:\n{context_string}\n\nQuestion: {user_query}\nAnswer concisely:"
        )
        client = self._get_openai_client()
        if client is None:
            return "OpenAI client is not configured."
        # Try preferred models in order, to maximize compatibility
        candidate_models = ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
        last_error: str | None = None
        for model_name in candidate_models:
            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": "Answer using only the provided context."},
                        {"role": "user", "content": prompt}
                    ]
                )
                return response.choices[0].message.content
            except Exception as e:
                last_error = str(e)
                continue
        # If all models failed, return a concise message so caller can fall back
        raise RuntimeError(f"OpenAI generation failed: {last_error or 'unknown error'}")

    def _execute_sql_from_query_llm(self, user_query: str) -> dict:
        """Generate SQL using OpenAI based on discovered schema and execute it."""
        client = self._get_openai_client()
        if client is None:
            return {"data": None, "error": "OpenAI client not configured for SQL generation."}
        schema_string = ""
        for table, columns in self.schema.items():
            column_defs = ", ".join([f"{col['name']} ({col['type']})" for col in columns])
            schema_string += f"Table {table} has columns: {column_defs}.\n"
        prompt = (
            "Generate a PostgreSQL SQL query ONLY, no explanation. Use the provided schema. "
            f"Schema:\n{schema_string}\nQuestion: {user_query}\nSQL:"
        )
        try:
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You translate questions to safe, minimal PostgreSQL queries."},
                    {"role": "user", "content": prompt}
                ]
            )
            sql_query = completion.choices[0].message.content.strip().strip('`')
            # Basic guardrails: only allow SELECT
            if not re.match(r"^select\s", sql_query, flags=re.IGNORECASE):
                return {"data": None, "error": "Generated SQL is not a SELECT query."}
            with self.engine.connect() as connection:
                result = connection.execute(text(sql_query))
                results_as_dict = [row._asdict() for row in result]
            return {"data": results_as_dict, "error": None}
        except Exception as e:
            return {"data": None, "error": "Failed to generate or execute SQL."}

    def _extract_keywords(self, text: str) -> list:
        words = re.findall(r"\b[a-zA-Z][a-zA-Z\-']{1,}\b", text.lower())
        stop = {
            'who','is','the','a','an','of','for','and','or','to','in','on','at','from','about','with','by','as','what','which','that','this','these','those','please','tell','me','show','give','find','how','many'
        }
        return [w for w in words if w not in stop]

    def _filter_chunks_by_query(self, chunks: list, query_text: str) -> list:
        # If a person name appears (e.g., "who is alice"), strictly filter by that name
        name = self._extract_person_name(query_text)
        if name:
            name_lower = name.lower()
            strict = []
            for ch in chunks:
                chunk_text = ch.get('chunk', '')
                # whole-word match to avoid partials
                if re.search(r"\\b" + re.escape(name_lower) + r"\\b", chunk_text.lower()):
                    strict.append(ch)
            if strict:
                return strict

        # Otherwise, generic keyword filter
        keywords = self._extract_keywords(query_text)
        if not keywords:
            return chunks
        filtered = []
        for ch in chunks:
            chunk_text = ch.get('chunk','').lower()
            if any(k in chunk_text for k in keywords):
                filtered.append(ch)
        return filtered

    def _extract_person_name(self, query_text: str) -> str | None:
        q = query_text.strip()
        # Heuristic 1: after 'who is'
        m = re.search(r"who\s+is\s+([a-zA-Z][a-zA-Z\-']+(?:\s+[a-zA-Z][a-zA-Z\-']+)*)", q, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            # keep only first two words (first and last name) to reduce noise
            parts = candidate.split()
            if parts:
                return " ".join(parts[:2])
        # Heuristic 2: return first capitalized token if present
        caps = re.findall(r"\b[A-Z][a-z]+\b", q)
        if caps:
            return caps[0]
        return None

    def _classify_query(self, user_query: str) -> str:
        # ... (This function remains the same)
        query_lower = user_query.lower()
        sql_keywords = ['average', 'salary', 'department', 'count', 'list', 'show me', 'how many', 'employees']
        doc_keywords = ['resume', 'skills', 'experience', 'performance review', 'contract', 'who is']
        is_sql = any(keyword in query_lower for keyword in sql_keywords)
        is_doc = any(keyword in query_lower for keyword in doc_keywords)
        if 'who is' in query_lower: return "document"
        if is_sql and is_doc: return "hybrid"
        if is_doc: return "document"
        return "sql"

    def _find_best_match(self, word: str, choices: set) -> str | None:
        # ... (This function remains the same)
        if not choices: return None
        best_match, score = process.extractOne(word, choices)
        return best_match if score > 80 else None

    def _construct_sql(self, user_query: str):
        # ... (This function remains the same)
        words = re.findall(r'\b\w+\b', user_query.lower())
        aggregate_function = None
        if 'count' in words or 'how many' in user_query.lower(): aggregate_function = 'COUNT(*)'
        elif 'average' in words or 'avg' in words: aggregate_function = 'AVG'
        target_columns, target_tables = [], set()
        for word in words:
            matched_column = self._find_best_match(word, self.all_columns)
            if matched_column:
                target_columns.append(matched_column)
                target_tables.add(self.table_map[matched_column])
        if not target_columns:
            for word in words:
                matched_table = self._find_best_match(word, set(self.schema.keys()))
                if matched_table:
                    target_tables.add(matched_table); target_columns.append('*'); break
        
        # --- THIS IS THE NEW SAFETY CHECK ---
        if not target_tables:
            return None, None, "Could not identify any relevant tables in your query."

        from_clause = f"FROM {list(target_tables)[0]}"
        if aggregate_function == 'COUNT(*)':
            select_clause = "SELECT COUNT(*)"
        elif aggregate_function == 'AVG':
            numeric_cols = [col for col in target_columns if col != '*']
            if not numeric_cols: return None, None, "Please specify a column to average."
            select_clause = f"SELECT AVG({numeric_cols[0]})"
        else:
            select_clause = f"SELECT {', '.join(list(set(target_columns)))}"
        return from_clause, select_clause, None