# © Dinesan Salimkumar. All rights reserved for original contributions.

from fastapi import FastAPI
from claims_api import router

app = FastAPI(
    title="Multilingual AI Claims Platform",
    description="AI-assisted motor insurance claims intake API.",
    version="0.1.0",
)
app.include_router(router)


@app.get("/health", tags=["System"])
def health_check():
    """Check whether the API is running."""
    return {"status": "ok"}