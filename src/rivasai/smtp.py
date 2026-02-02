import email
from email import policy
from aiosmtpd.handlers import Message
from sqlmodel import Session
from src.rivasai.models import Email
from src.rivasai.services.identity import IdentityService

class RivasSMTPHandler:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    async def handle_DATA(self, server, session, envelope):
        peer = session.peer
        mail_from = envelope.mail_from
        rcpt_tos = envelope.rcpt_tos
        data = envelope.content  # This is bytes

        # Parse the email
        msg = email.message_from_bytes(data, policy=policy.default)
        subject = msg.get("subject", "")
        body = ""

        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    body = part.get_content()
                    break
        else:
            body = msg.get_content()

        # Store in DB
        # Note: We are creating a new session here for this transaction
        with self.session_factory() as db:
            service = IdentityService(db)

            for recipient in rcpt_tos:
                db_email = Email(
                    sender=mail_from,
                    recipient=recipient,
                    subject=subject,
                    body=body
                )
                db.add(db_email)

                # Check for verification
                # We need to commit first to get an ID? Not strictly necessary for logic,
                # but good for data integrity if we pass the object.
                # However, IdentityService.process_verification_email expects an object.

                # If it's a verification email, process it immediately
                if "verify@" in recipient:
                    # Flush to ensure email has ID if needed (though process_verification_email uses fields)
                    service.process_verification_email(db_email)

            db.commit()

        return '250 Message accepted for delivery'
