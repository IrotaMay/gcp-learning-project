from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import analyze, query, schema

app = FastAPI(title="BQ + Vertex AI Analytics API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(query.router)
app.include_router(analyze.router)
app.include_router(schema.router)


@app.get("/health")
def health():
    return {"status": "ok", "project": settings.gcp_project_id}
