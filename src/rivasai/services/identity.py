import secrets
import string
from typing import Optional
from sqlmodel import Session, select
from src.rivasai.models import User, Agent
from src.settings import settings

class MaxAgentsReachedError(Exception):
    pass

class HandleTakenError(Exception):
    pass

class IdentityService:
    def __init__(self, session: Optional[Session]):
        self.session = session

    def normalize_email(self, email: str) -> str:
        """
        Normalizes email by lowercasing and stripping +tags.
        jane+tag@gmail.com -> jane@gmail.com
        """
        email = email.lower().strip()
        try:
            local, domain = email.split('@')
            local = local.split('+')[0]
            return f"{local}@{domain}"
        except ValueError:
            return email # Return as is if invalid format, validation happens elsewhere

    def generate_verification_code(self) -> str:
        """Generates a code like VERIFY-8X92-2MKA"""
        # simplified for readability, can be more complex
        chars = string.ascii_uppercase + string.digits
        code = ''.join(secrets.choice(chars) for _ in range(8))
        return f"VERIFY-{code}"

    def request_identity(self, handle: str, human_email: str) -> Agent:
        normalized_email = self.normalize_email(human_email)

        # Check if handle is taken
        existing_agent = self.session.exec(select(Agent).where(Agent.handle == handle)).first()
        if existing_agent:
            raise HandleTakenError(f"Handle {handle} is already taken.")

        # Check or Create User
        user = self.session.exec(select(User).where(User.email == normalized_email)).first()
        if not user:
            user = User(email=normalized_email)
            self.session.add(user)
            self.session.commit()
            self.session.refresh(user)

        # Check limits
        # We need to count existing agents.
        # Note: If we allow deleting agents later, we might need to check 'active' status.
        # For now, strict 5 limit per user.
        # We need to refresh the relationship or do a count query
        agent_count = len(user.agents)
        if agent_count >= 5:
            raise MaxAgentsReachedError("User has reached the maximum limit of 5 agents.")

        # Create Agent
        verification_code = self.generate_verification_code()
        agent_email = f"{handle}@{settings.DOMAIN}"

        agent = Agent(
            handle=handle,
            email_address=agent_email,
            user_id=user.id,
            verification_code=verification_code,
            status="PENDING"
        )
        self.session.add(agent)
        self.session.commit()
        self.session.refresh(agent)

        return agent

    def process_verification_email(self, email_obj: "Email") -> bool:
        """
        Processes an email to check if it verifies a pending agent.
        """
        # Basic check: is it sent to the verify address?
        # We assume the caller checks or we check here.
        # Let's check here to be safe, though strict logic might reside in SMTP handler routing.
        if "verify@" not in email_obj.recipient:
            return False

        # Try to find the code in the subject
        # We assume the code is the subject or contained in it
        # For robustness: Look for "VERIFY-" pattern or just exact match
        subject = email_obj.subject.strip()

        # Security: We query by the code.
        # Since codes are high entropy, a collision is unlikely.
        # But we must ensure the sender matches.

        # Check if subject contains a code
        # A simple approach: Query all pending agents and check if their code is in subject?
        # No, that's O(N).
        # Better: Extract candidate code from subject.
        # Assumption: Subject is EXACTLY the code or "Re: <Code>"

        # Let's do a direct lookup if the subject *is* the code first
        code_candidate = subject
        agent = self.session.exec(select(Agent).where(Agent.verification_code == code_candidate)).first()

        if not agent:
            # Try splitting by space to find the code if it's in a sentence?
            # For now, let's keep it strict: Subject MUST contain the code.
            # We can't query by "contains" easily in reverse.
            # Let's rely on strict equality or suffix for now as per "Moltbook" precision.
            return False

        if agent.status != "PENDING":
            return False

        # Verify Sender
        # We need to normalize the sender's email to match our stored user email
        normalized_sender = self.normalize_email(email_obj.sender)

        # Load user
        if not agent.user:
            return False # Should not happen

        if agent.user.email != normalized_sender:
            return False # Security check failed

        # Success
        agent.status = "VERIFIED"
        agent.verification_code = None # Consume the code
        self.session.add(agent)
        self.session.commit()
        return True
