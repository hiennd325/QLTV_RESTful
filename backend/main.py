import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from config import load_config
from backend.database import Database
from backend.routers import (
    auth_router, users_router, books_router, categories_router,
    members_router, borrows_router, overdue_router, dashboard_router, reports_router,
)

cfg = load_config()
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
os.makedirs(os.path.join(UPLOAD_DIR, "covers"), exist_ok=True)

app = FastAPI(
    title="LibMaster RESTful API",
    description="Hệ thống quản lý thư viện hiện đại cung cấp đầy đủ RESTful API cho Sách, Thể loại, Độc giả, Mượn/Trả, Cảnh báo quá hạn, Người dùng và Báo cáo.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth_router, users_router, books_router, categories_router, members_router, borrows_router, overdue_router, dashboard_router, reports_router):
    app.include_router(r)


@app.get("/", tags=["General"])
def root():
    return {"app": "LibMaster RESTful API", "version": "2.0.0", "docs": "/docs", "redoc": "/redoc", "status": "running"}


@app.get("/health", tags=["General"])
def health_check():
    db = Database(cfg)
    if db.connection_error:
        return {"status": "unhealthy", "database_error": db.connection_error}
    return {"status": "healthy", "database": "connected"}


if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8080, reload=True)
