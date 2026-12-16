from fastapi import FastAPI

from app.api.jobs import router as jobs_router

app = FastAPI(
    title="Distributed Job Processing Platform - Broker",
    version="0.1.0",
)
app.include_router(jobs_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
