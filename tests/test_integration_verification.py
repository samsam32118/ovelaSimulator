import pytest
import asyncio
from aiosmtpd.controller import Controller
from smtplib import SMTP
from sqlmodel import select
from src.rivasai.models import Agent
from src.rivasai.services.identity import IdentityService
from src.rivasai.smtp import RivasSMTPHandler

@pytest.mark.asyncio
async def test_smtp_integration_verifies_agent(session):
    # 1. Setup: Request an identity
    service = IdentityService(session)
    handle = "agent88"
    human_email = "boss@example.com"
    agent = service.request_identity(handle, human_email)
    code = agent.verification_code

    # Commit so the SMTP handler (which shares the session factory but might open new transaction) sees it.
    session.commit()

    # Custom factory to prevent session closure
    class TestSessionFactory:
        def __call__(self):
            return self
        def __enter__(self):
            return session
        def __exit__(self, exc_type, exc_val, exc_tb):
            # Don't close the session
            pass

    # 2. Start SMTP Server
    handler = RivasSMTPHandler(session_factory=TestSessionFactory())
    controller = Controller(handler, hostname='127.0.0.1', port=8026)
    controller.start()

    try:
        # 3. Send Verification Email
        with SMTP('127.0.0.1', 8026) as smtp:
            smtp.sendmail(
                human_email,
                ["verify@rivasai.com"],
                f"Subject: {code}\r\n\r\nVerify me."
            )

        await asyncio.sleep(0.2)

        # 4. Verify Agent Status
        # The session was committed in the handler, so we need to refresh or re-query
        # Because we prevented close, the object should still be attached (just expired)
        # OR we just query it fresh by ID

        refreshed_agent = session.get(Agent, agent.id)
        assert refreshed_agent.status == "VERIFIED"
        assert refreshed_agent.verification_code is None

    finally:
        controller.stop()
