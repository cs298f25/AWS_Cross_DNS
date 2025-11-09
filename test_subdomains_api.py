import pytest

from app import create_app
from subdomains import Subdomains
from in_memory_storage import InMemoryStorage

MISSING_TOKEN_ERROR = {"error": "UNAUTHORIZED", "message": "Bearer token is missing"}
MISSING_FIELD_ERROR = {"error": "VALIDATION_ERROR", "message": "course, name, and ipAddress are required"}
INVALID_TOKEN_ERROR = {"error": "UNAUTHORIZED", "message": "Bearer token is missing or malformed"}
INVALID_BODY_ERROR = {"error": "VALIDATION_ERROR", "message": "Request body must be a JSON object"}
INVALID_IP_ERROR = {"error": "VALIDATION_ERROR", "message": "ipAddress must be a valid IPv4 address"}
FORBIDDEN_ERROR = {
    "error": "FORBIDDEN",
    "message": "Token does not authorize the requested student and course",
}


@pytest.fixture
def memory_storage():
    return InMemoryStorage()


@pytest.fixture
def subdomain_service(memory_storage):
    return Subdomains(memory_storage)


@pytest.fixture
def client(subdomain_service):
    app = create_app(subdomain_service)
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def test_subdomains_empty_list_returns_empty_data(client):
    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {"data": []}


def test_subdomains_single_student_without_ip(client, memory_storage):
    memory_storage.add_assignment(
        subdomain="studenta101.moraviancs.click",
        ip_address=None,
        last_modified_at=None,
    )

    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {
        "data": [
            {
                "subdomain": "studenta101.moraviancs.click",
                "ipAddress": None,
                "lastModifiedAt": None,
            }
        ]
    }


def test_subdomains_single_student_with_ip(client, memory_storage):
    memory_storage.add_assignment(
        subdomain="studenta101.moraviancs.click",
        ip_address="192.0.2.10",
        last_modified_at="2025-11-08T20:43:42Z",
    )

    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {
        "data": [
            {
                "subdomain": "studenta101.moraviancs.click",
                "ipAddress": "192.0.2.10",
                "lastModifiedAt": "2025-11-08T20:43:42Z",
            }
        ]
    }


def test_subdomains_representation_matches_seed_data(client, memory_storage):
    memory_storage.add_assignment(
        subdomain="studenta101.moraviancs.click",
        ip_address="192.0.2.10",
        last_modified_at="2025-11-08T20:43:42Z",
    )
    memory_storage.add_assignment(
        subdomain="studentb101.moraviancs.click",
        ip_address=None,
        last_modified_at=None,
    )
    memory_storage.add_assignment(
        subdomain="studenta201.moraviancs.click",
        ip_address=None,
        last_modified_at="2025-11-08T20:43:42Z",
    )
    memory_storage.add_assignment(
        subdomain="studentc201.moraviancs.click",
        ip_address="198.51.100.7",
        last_modified_at="2025-11-08T20:43:42Z",
    )

    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {
        "data": [
            {
                "subdomain": "studenta101.moraviancs.click",
                "ipAddress": "192.0.2.10",
                "lastModifiedAt": "2025-11-08T20:43:42Z",
            },
            {
                "subdomain": "studentb101.moraviancs.click",
                "ipAddress": None,
                "lastModifiedAt": None,
            },
            {
                "subdomain": "studenta201.moraviancs.click",
                "ipAddress": None,
                "lastModifiedAt": "2025-11-08T20:43:42Z",
            },
            {
                "subdomain": "studentc201.moraviancs.click",
                "ipAddress": "198.51.100.7",
                "lastModifiedAt": "2025-11-08T20:43:42Z",
            },
        ]
    }


def test_setip_requires_bearer_token(client):
    response = client.post(
        "/setip",
        json={"course": "101", "name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 401
    assert response.get_json() == MISSING_TOKEN_ERROR


def test_setip_rejects_non_bearer_header(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Token abc"},
        json={"course": "101", "name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 401
    assert response.get_json() == INVALID_TOKEN_ERROR


def test_setip_rejects_missing_token_value(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer "},
        json={"course": "101", "name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 401
    assert response.get_json() == INVALID_TOKEN_ERROR


def test_setip_rejects_non_object_body(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json=["not", "an", "object"],
    )
    assert response.status_code == 400
    assert response.get_json() == INVALID_BODY_ERROR


def test_setip_requires_course(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 400
    assert response.get_json() == MISSING_FIELD_ERROR


def test_setip_requires_name(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"course": "101", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 400
    assert response.get_json() == MISSING_FIELD_ERROR


def test_setip_requires_ip_address(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"course": "101", "name": "studenta"},
    )
    assert response.status_code == 400
    assert response.get_json() == MISSING_FIELD_ERROR


def test_setip_requires_valid_ipv4(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"course": "101", "name": "studenta", "ipAddress": "not-an-ip"},
    )
    assert response.status_code == 400
    assert response.get_json() == INVALID_IP_ERROR


def test_setip_rejects_unknown_token(client, memory_storage):
    memory_storage.add_token(course="101", name="studenta", token="valid-token")
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer bad-token"},
        json={"course": "101", "name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ERROR


def test_setip_rejects_token_for_different_student(client, memory_storage):
    memory_storage.add_token(course="101", name="studenta", token="studenta-token")
    memory_storage.add_token(course="101", name="studentb", token="studentb-token")

    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer studentb-token"},
        json={"course": "101", "name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ERROR


def test_setip_rejects_token_for_different_course(client, memory_storage):
    memory_storage.add_token(course="101", name="studenta", token="course101-token")

    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer course101-token"},
        json={"course": "201", "name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ERROR
