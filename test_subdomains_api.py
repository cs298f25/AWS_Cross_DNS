import pytest

from app import create_app
from subdomains import Subdomains
from in_memory_storage import InMemoryStorage
from test_stub_subdomains import StubSubdomains

MISSING_TOKEN_ERROR = {"error": "UNAUTHORIZED", "message": "Bearer token is missing"}
MISSING_FIELD_ERROR = {"error": "VALIDATION_ERROR", "message": "name, label, and ipAddress are required"}
INVALID_TOKEN_ERROR = {"error": "UNAUTHORIZED", "message": "Bearer token is missing or malformed"}
INVALID_BODY_ERROR = {"error": "VALIDATION_ERROR", "message": "Request body must be a JSON object"}
INVALID_IP_ERROR = {"error": "VALIDATION_ERROR", "message": "ipAddress must be a valid IPv4 address"}
FORBIDDEN_ERROR = {
    "error": "FORBIDDEN",
    "message": "Token does not authorize the requested student",
}


@pytest.fixture
def memory_storage():
    return InMemoryStorage()


@pytest.fixture
def subdomain_service(memory_storage):
    # For HTTP tests, we use the stub instead
    # This fixture is kept for tests that need the real service
    from unittest.mock import Mock, patch
    mock_route53 = Mock()
    mock_route53.list_hosted_zones_by_name.return_value = {
        "HostedZones": [{
            "Name": "moraviancs.click.",
            "Id": "/hostedzone/TEST_ZONE_ID"
        }]
    }
    # Patch boto3.client to return our mock
    with patch('subdomains.boto3.client', return_value=mock_route53):
        return Subdomains(memory_storage, "moraviancs.click")


@pytest.fixture
def client(subdomain_service):
    app = create_app(subdomain_service)
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def test_subdomains_empty_list_returns_empty_data(client, memory_storage):
    memory_storage.add_student("studenta")
    memory_storage.add_student("studentb")
    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {"data": {"studenta": [], "studentb": []}}


def test_subdomains_single_student_with_ip(client, memory_storage):
    memory_storage.add_student("studenta")
    memory_storage.add_assignment(
        student="studenta",
        subdomain="studentaweb.moraviancs.click",
        ip_address="192.0.2.10",
        last_modified_at="2025-11-08T20:43:42Z",
    )

    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {
        "data": {
            "studenta": [
                {
                    "subdomain": "studentaweb.moraviancs.click",
                    "ipAddress": "192.0.2.10",
                    "lastModifiedAt": "2025-11-08T20:43:42Z",
                }
            ]
        }
    }


def test_subdomains_representation_matches_seed_data(client, memory_storage):
    memory_storage.add_student("studenta")
    memory_storage.add_student("studentb")
    memory_storage.add_student("studentc")
    memory_storage.add_assignment(
        student="studenta",
        subdomain="studentaweb.moraviancs.click",
        ip_address="192.0.2.10",
        last_modified_at="2025-11-08T20:43:42Z",
    )
    memory_storage.add_assignment(
        student="studentc",
        subdomain="studentcapp.moraviancs.click",
        ip_address="198.51.100.7",
        last_modified_at="2025-11-08T20:43:42Z",
    )

    response = client.get("/subdomains")
    assert response.status_code == 200
    assert response.get_json() == {
        "data": {
            "studenta": [
                {
                    "subdomain": "studentaweb.moraviancs.click",
                    "ipAddress": "192.0.2.10",
                    "lastModifiedAt": "2025-11-08T20:43:42Z",
                },
            ],
            "studentb": [],
            "studentc": [
                {
                    "subdomain": "studentcapp.moraviancs.click",
                    "ipAddress": "198.51.100.7",
                    "lastModifiedAt": "2025-11-08T20:43:42Z",
                },
            ],
        }
    }


def test_list_subdomains_returns_empty_lists_for_all_students(memory_storage, subdomain_service):
    memory_storage.add_student("studentb")
    memory_storage.add_student("studenta")
    grouped = subdomain_service.list_subdomains()
    assert grouped == {"studentb": [], "studenta": []}


def test_list_subdomains_groups_by_student(memory_storage, subdomain_service):
    memory_storage.add_student("studenta")
    memory_storage.add_student("studentb")
    memory_storage.add_assignment(
        student="studenta",
        subdomain="studentaweb.moraviancs.click",
        ip_address="192.0.2.10",
        last_modified_at="2025-11-08T20:43:42Z",
    )
    memory_storage.add_assignment(
        student="studenta",
        subdomain="studentadb.moraviancs.click",
        ip_address="192.0.2.11",
        last_modified_at="2025-11-08T20:43:42Z",
    )
    memory_storage.add_assignment(
        student="studentb",
        subdomain="studentbweb.moraviancs.click",
        ip_address="192.0.2.12",
        last_modified_at="2025-11-08T20:43:42Z",
    )

    grouped = subdomain_service.list_subdomains()

    assert set(grouped.keys()) == {"studenta", "studentb"}
    studenta_domains = {a.subdomain for a in grouped["studenta"]}
    assert studenta_domains == {"studentaweb.moraviancs.click", "studentadb.moraviancs.click"}
    studentb_domains = {a.subdomain for a in grouped["studentb"]}
    assert studentb_domains == {"studentbweb.moraviancs.click"}


def test_setip_requires_bearer_token(client):
    response = client.post(
        "/setip",
        json={"name": "studenta", "label": "web", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 401
    assert response.get_json() == MISSING_TOKEN_ERROR


def test_setip_rejects_non_bearer_header(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Token abc"},
        json={"name": "studenta", "label": "web", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 401
    assert response.get_json() == INVALID_TOKEN_ERROR


def test_setip_rejects_missing_token_value(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer "},
        json={"name": "studenta", "label": "web", "ipAddress": "198.51.100.7"},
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


def test_setip_requires_name(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"label": "web", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 400
    assert response.get_json() == MISSING_FIELD_ERROR


def test_setip_requires_label(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"name": "studenta", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 400
    assert response.get_json() == MISSING_FIELD_ERROR


def test_setip_requires_ip_address(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"name": "studenta", "label": "web"},
    )
    assert response.status_code == 400
    assert response.get_json() == MISSING_FIELD_ERROR


def test_setip_requires_valid_ipv4(client):
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer token"},
        json={"name": "studenta", "label": "web", "ipAddress": "not-an-ip"},
    )
    assert response.status_code == 400
    assert response.get_json() == INVALID_IP_ERROR


def test_setip_rejects_unknown_token(client, memory_storage):
    memory_storage.add_token(name="studenta", token="valid-token")
    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer bad-token"},
        json={"name": "studenta", "label": "web", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ERROR


def test_setip_rejects_token_for_different_student(client, memory_storage):
    memory_storage.add_token(name="studenta", token="studenta-token")
    memory_storage.add_token(name="studentb", token="studentb-token")

    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer studentb-token"},
        json={"name": "studenta", "label": "web", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ERROR


def test_setip_rejects_token_for_different_label_owner(client, memory_storage):
    memory_storage.add_token(name="studenta", token="studenta-token")

    response = client.post(
        "/setip",
        headers={"Authorization": "Bearer studenta-token"},
        json={"name": "studentx", "label": "web", "ipAddress": "198.51.100.7"},
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ERROR


@pytest.fixture
def stub_subdomain_service():
    return StubSubdomains()


def test_setip_success_calls_subdomain_service_set_ip(stub_subdomain_service):
    app = create_app(stub_subdomain_service)
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        response = test_client.post(
            "/setip",
            headers={"Authorization": "Bearer valid-token"},
            json={"name": "studenta", "label": "web", "ipAddress": "192.0.2.10"},
        )
        
        assert response.status_code == 200
        assert response.data == b""
        assert stub_subdomain_service.set_ip_called is True
        assert stub_subdomain_service.set_ip_args == ("studenta", "web", "192.0.2.10")
