import os, uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.core import get_db
from backend.routers.auth_users import auth_router, users_router
from backend.routers.catalog import books_router, categories_router, members_router
from backend.routers.circulation import borrows_router, overdue_router
from backend.routers.fines import fines_router
from backend.routers.analytics import dashboard_router, reports_router

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
os.makedirs(os.path.join(UPLOAD_DIR, "covers"), exist_ok=True)

app = FastAPI(title="LibMaster RESTful API", version="2.0.0", docs_url="/docs", redoc_url="/redoc")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for r in (auth_router, users_router, books_router, categories_router, members_router, borrows_router, overdue_router, fines_router, dashboard_router, reports_router):
    app.include_router(r)

@app.get("/", tags=["General"])
def root():
    return {"app": "LibMaster RESTful API", "version": "2.0.0", "docs": "/docs", "redoc": "/redoc", "status": "running"}

@app.get("/health", tags=["General"])
def health_check():
    try:
        get_db().scalar("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database_error": str(e)}

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8080, reload=True)
