"""
FastAPI Backend for Financial Analyst LangGraph
Integrates frontend with ML workflow
"""

from config import settings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import files_router, outputs_router, query_router, transactions_router

# Create FastAPI app
app = FastAPI(
    title=settings.app_title,
    description=settings.app_description,
    version=settings.app_version,
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

# Include routers
app.include_router(files_router)
app.include_router(query_router)
app.include_router(outputs_router)
app.include_router(transactions_router)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "message": "Financial Analyst API is running",
        "version": settings.app_version,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
