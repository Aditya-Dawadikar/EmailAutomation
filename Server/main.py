from fastapi import FastAPI
from pydantic import BaseModel
from pydantic import EmailStr
from fastapi import HTTPException

import email_controller

app = FastAPI(title="Email Automation API", version="0.1.0")


class Echo(BaseModel):
    message: str


class SendEmail(BaseModel):
    to_email: EmailStr
    subject: str = "Hello from Email Automation"
    body: str = "Hello! This is a test email."


@app.get("/")
async def root():
    return {"message": "Email Automation API", "status": "ok"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/echo")
async def echo(payload: Echo):
    return {"echo": payload.message}


@app.post("/send-email")
async def send_email(payload: SendEmail):
    try:
        email_controller.send_simple_email(
            to_email=payload.to_email, subject=payload.subject, body=payload.body
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "sent", "to": payload.to_email}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
