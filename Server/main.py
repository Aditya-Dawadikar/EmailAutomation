from fastapi import FastAPI
from pydantic import BaseModel

from controllers.user_controller import router as user_router
from controllers.email_api import router as email_router
from controllers.template_controller import router as template_router
from controllers.resume_controller import router as resume_router
import db


app = FastAPI(
    title="Email Automation API",
    version="0.1.0",
    description="API for email automation with user and send tracking",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


class Echo(BaseModel):
    message: str


@app.get("/")
async def root():
    return {"message": "Email Automation API", "status": "ok"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/echo")
async def echo(payload: Echo):
    return {"echo": payload.message}


@app.on_event("startup")
def on_startup():
    db.init_db()


app.include_router(user_router)
app.include_router(email_router)
app.include_router(template_router)
app.include_router(resume_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
