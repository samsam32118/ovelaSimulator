import pytest
from src.rivasai.services.identity import IdentityService
from src.rivasai.models import Email, Agent

def test_full_verification_flow(session):
    service = IdentityService(session)

    # 1. Agent Request
    handle = "agent007"
    human_email = "human@gmail.com"
    agent = service.request_identity(handle, human_email)
    code = agent.verification_code
    assert code.startswith("VERIFY-")

    # 2. Simulate Incoming Email
    email_obj = Email(
        sender="human@gmail.com",
        recipient="verify@rivasai.com",
        subject=f"{code}", # Exact match or contains
        body="Verify me please"
    )
    session.add(email_obj)
    session.commit()
    session.refresh(email_obj)

    # 3. Process Verification
    result = service.process_verification_email(email_obj)

    # 4. Verify Outcome
    assert result is True
    session.refresh(agent)
    assert agent.status == "VERIFIED"

def test_verification_wrong_sender(session):
    service = IdentityService(session)
    agent = service.request_identity("spy", "realowner@gmail.com")

    email_obj = Email(
        sender="hacker@gmail.com", # Wrong sender
        recipient="verify@rivasai.com",
        subject=agent.verification_code,
        body="Verify me"
    )

    result = service.process_verification_email(email_obj)
    assert result is False

    session.refresh(agent)
    assert agent.status == "PENDING"
