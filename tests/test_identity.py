import pytest
from src.rivasai.services.identity import IdentityService, MaxAgentsReachedError, HandleTakenError

def test_normalize_email():
    service = IdentityService(session=None)
    assert service.normalize_email("Jane.Doe+test@Gmail.com") == "jane.doe@gmail.com"
    assert service.normalize_email("user@example.com") == "user@example.com"

def test_request_identity_success(session):
    service = IdentityService(session)
    handle = "agent001"
    human_email = "human@gmail.com"

    agent = service.request_identity(handle, human_email)

    assert agent.handle == handle
    assert agent.status == "PENDING"
    assert agent.verification_code is not None
    assert agent.user.email == human_email

def test_request_identity_max_limit(session):
    service = IdentityService(session)
    human_email = "busy.human@gmail.com"

    # Create 5 agents
    for i in range(5):
        service.request_identity(f"agent_{i}", human_email)

    # Attempt 6th
    with pytest.raises(MaxAgentsReachedError):
        service.request_identity("agent_6", human_email)

def test_request_identity_handle_taken(session):
    service = IdentityService(session)
    service.request_identity("bond", "user1@gmail.com")

    with pytest.raises(HandleTakenError):
        service.request_identity("bond", "user2@gmail.com")
