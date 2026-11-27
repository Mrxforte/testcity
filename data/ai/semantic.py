import os
import requests
from django.db import connection

DIM = 768

def embed(text, task):
    model = os.environ["TEACHER_EMBEDDING_MODEL"]
    response = requests.post("https://generativelanguage.googleapis.com/v1beta/models/"+model+":embedContent",
        headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"]},
        json={"content":{"parts":[{"text":text[:12000]}]},"taskType":task,"outputDimensionality":DIM},timeout=30)
    response.raise_for_status()
    values = response.json()["embedding"]["values"]
    if len(values) != DIM:
        raise ValueError("Unexpected embedding dimension")
    return "["+",".join(str(float(x)) for x in values)+"]"

def initialize():
    with connection.cursor() as cursor:
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        cursor.execute("CREATE TABLE IF NOT EXISTS teacher_vectors (chunk_id bigint PRIMARY KEY, fingerprint varchar(64) NOT NULL, embedding vector(768) NOT NULL)")
        cursor.execute("CREATE INDEX IF NOT EXISTS teacher_vectors_hnsw ON teacher_vectors USING hnsw (embedding vector_cosine_ops)")

def retrieve(question, qs):
    vector = embed(question,"RETRIEVAL_QUERY")
    sql, params = qs.order_by().values("pk").query.sql_with_params()
    with connection.cursor() as cursor:
        cursor.execute("SELECT chunk_id FROM teacher_vectors WHERE chunk_id IN ("+sql+") ORDER BY embedding <=> %s::vector LIMIT 5",[*params,vector])
        ids = [row[0] for row in cursor.fetchall()]
    rows = qs.in_bulk(ids)
    return [rows[i] for i in ids if i in rows]
