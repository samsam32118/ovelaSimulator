import pytest
import asyncio
from aiosmtpd.controller import Controller
from smtplib import SMTP
from sqlmodel import select
from src.rivasai.models import Email

# We will need to import the handler once created.
# from src.rivasai.smtp import RivasSMTPHandler

@pytest.mark.asyncio
async def test_smtp_receives_email(session):
    from src.rivasai.smtp import RivasSMTPHandler

    # Setup Handler with the test session
    handler = RivasSMTPHandler(session_factory=lambda: session)
    controller = Controller(handler, hostname='127.0.0.1', port=8025)
    controller.start()

    try:
        # Send Email via smtplib
        with SMTP('127.0.0.1', 8025) as smtp:
            smtp.sendmail(
                "sender@example.com",
                ["verify@rivasai.com"],
                """Subject: Test Email\r\n\r\nThis is a test body."""
            )

        # Wait a bit for async processing
        await asyncio.sleep(0.1)

        # Verify it's in the DB
        email = session.exec(select(Email)).first()
        assert email is not None
        assert email.sender == "sender@example.com"
        assert email.recipient == "verify@rivasai.com"
        assert email.subject == "Test Email"
        assert "This is a test body" in email.body

    finally:
        controller.stop()
