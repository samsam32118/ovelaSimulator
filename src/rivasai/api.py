from fastapi import FastAPI, Depends, HTTPException, Query
from sqlmodel import Session, select, create_engine
from typing import List, Optional
from pydantic import BaseModel

from src.rivasai.models import Agent, Email
from src.rivasai.services.identity import IdentityService, MaxAgentsReachedError, HandleTakenError
from src.settings import settings

# Database Setup (sync for API)
connect_args = {}
if "sqlite" in settings.DATABASE_URL:
    connect_args["check_same_thread"] = False

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)

def get_session():
    with Session(engine) as session:
        yield session

app = FastAPI(title="RivasAI Identity System")

# DTOs
class IdentityRequest(BaseModel):
    handle: str
    human_email: str

class AgentResponse(BaseModel):
    handle: str
    email_address: str
    status: str
    verification_code: Optional[str] = None

class EmailResponse(BaseModel):
    id: int
    sender: str
    recipient: str
    subject: str
    body: str
    received_at: str

@app.post("/api/v1/identity/request", response_model=AgentResponse)
def request_identity(req: IdentityRequest, session: Session = Depends(get_session)):
    service = IdentityService(session)
    try:
        agent = service.request_identity(req.handle, req.human_email)
        return AgentResponse(
            handle=agent.handle,
            email_address=agent.email_address,
            status=agent.status,
            verification_code=agent.verification_code
        )
    except MaxAgentsReachedError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except HandleTakenError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.get("/api/v1/identity/status", response_model=AgentResponse)
def get_status(handle: str, session: Session = Depends(get_session)):
    agent = session.exec(select(Agent).where(Agent.handle == handle)).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return AgentResponse(
        handle=agent.handle,
        email_address=agent.email_address,
        status=agent.status,
        verification_code=agent.verification_code if agent.status == "PENDING" else None
    )

@app.get("/api/v1/inbox", response_model=List[EmailResponse])
def get_inbox(handle: str, session: Session = Depends(get_session)):
    agent = session.exec(select(Agent).where(Agent.handle == handle)).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    if agent.status != "VERIFIED":
        raise HTTPException(status_code=403, detail="Agent not verified")

    # Query emails sent to this agent's address
    emails = session.exec(select(Email).where(Email.recipient == agent.email_address)).all()

    return [
        EmailResponse(
            id=e.id,
            sender=e.sender,
            recipient=e.recipient,
            subject=e.subject,
            body=e.body,
            received_at=e.received_at.isoformat()
        )
        for e in emails
    ]
