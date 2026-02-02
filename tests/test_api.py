from fastapi.testclient import TestClient
import pytest
from src.rivasai.api import app, get_session

# We need to override the dependency to use the test session
# However, TestClient with overrides can be tricky with pytest fixtures.
# A simpler way is to just use the `client` fixture if we define it in conftest
# or manual override here.

@pytest.fixture(name="client")
def client_fixture(session):
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

def test_request_identity(client):
    response = client.post("/api/v1/identity/request", json={
        "handle": "agent99",
        "human_email": "boss@example.com"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["handle"] == "agent99"
    assert data["verification_code"].startswith("VERIFY-")
    assert data["status"] == "PENDING"

def test_check_status(client, session):
    # Create agent manually or via API
    from src.rivasai.models import Agent, User

    response = client.post("/api/v1/identity/request", json={
        "handle": "agent100",
        "human_email": "boss@example.com"
    })
    handle = response.json()["handle"]

    response = client.get(f"/api/v1/identity/status?handle={handle}")
    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"

def test_inbox_empty(client):
    # Try to get inbox for non-existent or unverified agent
    response = client.get("/api/v1/inbox?handle=agent_ghost")
    assert response.status_code == 404 # Or 401 if we had auth

def test_inbox_read(client, session):
    from src.rivasai.models import Agent, User, Email
    from datetime import datetime

    # Create Verified Agent
    user = User(email="test@example.com")
    session.add(user)
    session.flush()
    agent = Agent(handle="readtest", email_address="readtest@rivasai.com", user_id=user.id, status="VERIFIED")
    session.add(agent)
    session.flush()

    # Add Email
    email = Email(
        sender="sender@example.com",
        recipient="readtest@rivasai.com",
        subject="Hello",
        body="World",
        agent_id=agent.id
    )
    session.add(email)
    session.commit()

    response = client.get(f"/api/v1/inbox?handle={agent.handle}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["subject"] == "Hello"
