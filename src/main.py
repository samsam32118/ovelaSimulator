import uvicorn
from aiosmtpd.controller import Controller
from sqlmodel import Session, SQLModel

from src.rivasai.smtp import RivasSMTPHandler
from src.rivasai.api import engine
from src.settings import settings

def start_smtp():
    # Create tables if they don't exist
    SQLModel.metadata.create_all(engine)

    handler = RivasSMTPHandler(session_factory=lambda: Session(engine))
    controller = Controller(handler, hostname=settings.SMTP_HOSTNAME, port=settings.SMTP_PORT)
    controller.start()
    print(f"SMTP Server running on {settings.SMTP_HOSTNAME}:{settings.SMTP_PORT}")
    return controller

if __name__ == "__main__":
    print(f"Starting RivasAI in {settings.ENV} mode")

    # Start SMTP Server
    smtp_controller = start_smtp()

    try:
        # Start API Server
        print(f"Starting API on {settings.API_HOST}:{settings.API_PORT}")
        uvicorn.run("src.rivasai.api:app", host=settings.API_HOST, port=settings.API_PORT, reload=False)
    finally:
        print("Stopping SMTP Server...")
        smtp_controller.stop()
