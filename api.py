# © Dinesan Salimkumar. All rights reserved for original contributions.

from fastapi import FastAPI
from claims_api import router
from mock_insurer import router as mock_router
from speech_api import router as speech_router

app = FastAPI(
    title="Multilingual AI Claims Platform",
    description="AI-assisted motor insurance claims intake API.",
    version="0.1.0",
)
app.include_router(router)
app.include_router(mock_router)
app.include_router(speech_router)


@app.get("/health", tags=["System"])
def health_check():
    """Check whether the API is running."""
    return {"status": "ok"}