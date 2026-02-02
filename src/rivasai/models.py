from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship
from datetime import datetime

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)  # Normalized email
    created_at: datetime = Field(default_factory=datetime.utcnow)

    agents: List["Agent"] = Relationship(back_populates="user")

class Agent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    handle: str = Field(index=True, unique=True) # e.g. "agent007"
    email_address: str = Field(index=True, unique=True) # e.g. "agent007@rivasai.com"
    status: str = Field(default="PENDING") # PENDING, VERIFIED
    verification_code: Optional[str] = None

    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    user: Optional[User] = Relationship(back_populates="agents")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    emails: List["Email"] = Relationship(back_populates="agent")

class Email(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    sender: str
    recipient: str = Field(index=True)
    subject: str
    body: str
    received_at: datetime = Field(default_factory=datetime.utcnow)

    agent_id: Optional[int] = Field(default=None, foreign_key="agent.id")
    agent: Optional[Agent] = Relationship(back_populates="emails")
