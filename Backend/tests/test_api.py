import pytest

import database
import repository
from app import app
from tokens import create_token


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_api.db"

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        test_db
    )

    database.create_tables()

    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture
def make_headers(client):
    counter = 0

    def make(role="member"):
        nonlocal counter
        counter += 1
        response = client.post(
            "/api/auth/register",
            json={
                "name": "API Test User",
                "email": f"api-user-{counter}@afaq.org",
                "password": "secret123",
            },
        )
        user = response.get_json()["user"]
        if role != "member":
            repository.update_user_role(user["id"], role)
            user = repository.get_user(user["id"])
        return {"Authorization": f"Bearer {create_token(user)}"}

    return make


def test_api_home(client):
    response = client.get("/api")

    assert response.status_code == 200
    assert response.get_json()["message"] == (
        "Afaq Foundation API is running."
    )


def test_register(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Afaq Member",
            "email": "member@afaq.org",
            "password": "secret123"
        }
    )

    data = response.get_json()

    assert response.status_code == 201
    assert data["user"]["email"] == "member@afaq.org"
    assert data["token"]

    # Password hashes must NEVER be returned
    assert "password_hash" not in data["user"]


def test_login(client):
    client.post(
        "/api/auth/register",
        json={
            "name": "Afaq Member",
            "email": "member@afaq.org",
            "password": "secret123"
        }
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "member@afaq.org",
            "password": "secret123"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["user"]["role"] == "member"
    assert data["token"]
    assert "password_hash" not in data["user"]


def test_wrong_login(client):
    client.post(
        "/api/auth/register",
        json={
            "name": "Afaq Member",
            "email": "member@afaq.org",
            "password": "secret123"
        }
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "member@afaq.org",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 401


def test_create_project(client, make_headers):
    response = client.post(
        "/api/projects",
        headers=make_headers("project_manager"),
        json={
            "title": "Education Without Barriers",
            "description": "Supporting education.",
            "category": "Education",
            "location": "Kenya",
            "target_amount": 100000
        }
    )

    assert response.status_code == 201

    project = response.get_json()

    assert project["title"] == (
        "Education Without Barriers"
    )

    assert project["amount_raised"] == 0.0


def test_get_projects(client):
    repository.create_project(
        "Education Project",
        "Education support.",
        "Education",
        "Nairobi",
        100000
    )

    response = client.get("/api/projects")

    assert response.status_code == 200
    assert len(response.get_json()) == 1


def test_get_missing_project(client):
    response = client.get("/api/projects/999")

    assert response.status_code == 404


def test_api_donation_updates_project(client, make_headers):
    user_response = client.post(
        "/api/auth/register",
        json={
            "name": "Afaq Donor",
            "email": "donor@afaq.org",
            "password": "secret123"
        }
    )

    donor_id = user_response.get_json()["user"]["id"]

    project_response = client.post(
        "/api/projects",
        headers=make_headers("project_manager"),
        json={
            "title": "Food Support",
            "description": "Supporting families.",
            "category": "Food",
            "location": "Nairobi",
            "target_amount": 50000
        }
    )

    project_id = project_response.get_json()["id"]

    donation_response = client.post(
        "/api/donations",
        headers={"Authorization": f"Bearer {user_response.get_json()['token']}"},
        json={
            "donor_id": donor_id + 100,
            "project_id": project_id,
            "amount": 5000,
            "payment_method": "M-Pesa"
        }
    )

    assert donation_response.status_code == 201
    assert donation_response.get_json()["donor_id"] == donor_id

    project_response = client.get(
        f"/api/projects/{project_id}"
    )

    project = project_response.get_json()

    assert project["amount_raised"] == 5000.0


def test_create_event(client, make_headers):
    response = client.post(
        "/api/events",
        headers=make_headers("project_manager"),
        json={
            "title": "Community Food Drive",
            "description": "Food distribution.",
            "location": "Nairobi",
            "event_date": "2026-10-10",
            "capacity": 50
        }
    )

    assert response.status_code == 201

    event = response.get_json()

    assert event["capacity"] == 50
    assert event["status"] == "upcoming"


def test_volunteer_registration(client, make_headers):
    user_response = client.post(
        "/api/auth/register",
        json={
            "name": "Volunteer Member",
            "email": "volunteer@afaq.org",
            "password": "secret123"
        }
    )

    member_id = user_response.get_json()["user"]["id"]

    event_response = client.post(
        "/api/events",
        headers=make_headers("project_manager"),
        json={
            "title": "Community Event",
            "description": "Helping the community.",
            "location": "Nairobi",
            "event_date": "2026-10-10",
            "capacity": 20
        }
    )

    event_id = event_response.get_json()["id"]

    response = client.post(
        f"/api/events/{event_id}/volunteers",
        headers={"Authorization": f"Bearer {user_response.get_json()['token']}"},
        json={
            "member_id": member_id + 100
        }
    )

    assert response.status_code == 201

    volunteer = response.get_json()

    assert volunteer["member_id"] == member_id
    assert volunteer["event_id"] == event_id
    

def test_update_project_status_accepts_upcoming(client, make_headers):
    project_id = repository.create_project(
        title="Upcoming Project",
        description="Project launching soon.",
        category="Education",
        location="Nairobi",
        target_amount=25000
    )

    response = client.patch(
        f"/api/projects/{project_id}/status",
        headers=make_headers("project_manager"),
        json={"status": "upcoming"}
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "upcoming"


def test_protected_routes_reject_missing_or_invalid_tokens(client):
    missing = client.post("/api/projects", json={})
    invalid = client.post(
        "/api/events",
        headers={"Authorization": "Bearer invalid.token.value"},
        json={},
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401


def test_member_cannot_create_project_or_list_private_records(
    client, make_headers
):
    headers = make_headers()

    create_project_response = client.post(
        "/api/projects",
        headers=headers,
        json={
            "title": "Restricted project",
            "description": "Not allowed.",
            "category": "Education",
            "location": "Nairobi",
            "target_amount": 1000,
        },
    )
    project_id = repository.create_project(
        "Test project", "Description", "Education", "Nairobi", 1000
    )
    event_id = repository.create_event(
        "Test event", "Description", "Nairobi", "2026-10-10", 10
    )
    project_donations_response = client.get(
        f"/api/projects/{project_id}/donations", headers=headers
    )
    event_volunteers_response = client.get(
        f"/api/events/{event_id}/volunteers", headers=headers
    )

    assert create_project_response.status_code == 403
    assert project_donations_response.status_code == 403
    assert event_volunteers_response.status_code == 403


def test_demo_mode_blocks_donations(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")

    response = client.post(
        "/api/donations",
        json={},
        headers={"Authorization": "Bearer " + create_token(
            repository.get_user(repository.create_user("Demo", "demo@example.com"))
        )},
    )

    assert response.status_code == 403
