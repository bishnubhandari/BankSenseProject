from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import init_db
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import routers
from app.api import banks, chat, scraping, documents, auth, analytics, agentic, scraping_v2, scraping_v3, external_apis, workflows, websocket as ws_router, live_agent

# Create FastAPI app
app = FastAPI(
    title="BankSense API",
    description="AI-powered banking information portal for Nepalese banks",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex="https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directory if it doesn't exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(banks.router, prefix="/api", tags=["Banks"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(scraping.router, prefix="/api/scraping", tags=["Scraping"])
app.include_router(scraping_v2.router, prefix="/api/scraping/v2", tags=["Scraping V2"])
app.include_router(scraping_v3.router, prefix="/api/scraping/v3", tags=["Scraping V3"])
app.include_router(documents.router, prefix="/api/admin", tags=["Documents"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(agentic.router, prefix="/api/agentic", tags=["Agentic AI"])
app.include_router(external_apis.router)
app.include_router(workflows.router, prefix="/api/admin/workflows", tags=["Workflows"])
app.include_router(ws_router.router, prefix="/ws", tags=["WebSocket"])
app.include_router(live_agent.router, prefix="/api/live-agent", tags=["Live Agent"])
from app.api import external_mock
app.include_router(external_mock.router, prefix="/api/external", tags=["External Mock API"])

from app.api import admin
app.include_router(admin.router, prefix="/api/admin", tags=["Admin Control"])


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()
    print("✅ Database initialized")
    print(f"✅ BankSense API running on {settings.BACKEND_URL}")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to BankSense API",
        "version": "1.0.0",
        "docs": "/api/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
