from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.config import FRONTEND_DIR
from app.database import get_db, init_db
from app.models import InterviewSession, InterviewQuestion, InterviewAnswer, InterviewReport, User
from app.routers.auth import request_has_access, require_access, router as auth_router
from app.routers.interviews import router as interviews_router
from app.routers.resume import router as resume_router
from app.routers.reports import router as reports_router
from sqlalchemy.orm import Session

app = FastAPI(title="AI Interview Practice Platform", version="1.0")
app.include_router(interviews_router, dependencies=[Depends(require_access)])
app.include_router(resume_router, dependencies=[Depends(require_access)])
app.include_router(reports_router, dependencies=[Depends(require_access)])
app.include_router(auth_router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "AI Interview Practice Platform"}


@app.get("/")
def landing():
    return FileResponse(FRONTEND_DIR / "landing.html")


@app.get("/landing")
def landing_redirect():
    return RedirectResponse("/", status_code=303)


@app.get("/index.html")
def index_redirect():
    return RedirectResponse("/app", status_code=303)


@app.get("/app")
def interview_app(request: Request, db: Session = Depends(get_db)):
    if not request_has_access(request, db):
        return RedirectResponse(
            "/login",
            status_code=303,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
    return FileResponse(
        FRONTEND_DIR / "index.html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@app.get("/style.css")
def dashboard_style():
    return FileResponse(
        FRONTEND_DIR / "style.css",
        media_type="text/css",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@app.get("/app.js")
def dashboard_script():
    return FileResponse(
        FRONTEND_DIR / "app.js",
        media_type="text/javascript",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
