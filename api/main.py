from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from api.routers.scans import router as scans_router
from api.routers.badges import router as badges_router
from api import db

app = FastAPI(title="GRC Trust Score Platform", version="1.0.0")

# CORS — open to all origins so the deployed Vercel frontend and any
# preview deployments can reach the API without CORS preflight failures.
# Custom headers (x-session-token) require explicit allow_headers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,   # must be False when allow_origins=["*"]
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(scans_router)
app.include_router(badges_router)

# Mount static files for SVG badge serving
BADGES_DIR = "badges"
os.makedirs(BADGES_DIR, exist_ok=True)
app.mount("/static/badges", StaticFiles(directory=BADGES_DIR), name="badges")

@app.on_event("startup")
async def startup_event():
    db.init_db()

@app.get("/health")
async def health():
    return {"status": "ok"}
