# src/app/main.py
from fastapi import FastAPI
from smart_data_pipeline.config import settings
from smart_data_pipeline.routers import auth,pipeline

app = FastAPI(title=settings.PROJECT_NAME)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(pipeline.router, prefix=settings.API_V1_STR)

@app.get("/")
async def root():
    return {
        "message": "Smart Asset & Data Pipeline API is online",
        "docs": "/docs"
    }