from fastapi import FastAPI

from app.routes.webhooks import router as webhooks_router

from app.database import initialize_database

from pathlib import Path
from fastapi.responses import FileResponse

app = FastAPI()
initialize_database()
app.include_router(webhooks_router)

@app.get("/",include_in_schema=False)
def dashboard():
    page_path=Path(__file__).parent/"static"/"index.html"
    return FileResponse(page_path)

@app.get("/health")
def health_check():
    return {"status": "ok"}