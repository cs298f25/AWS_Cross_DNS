import pytest

from app import create_app
from subdomains import Subdomains
from in_memory_storage import InMemoryStorage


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
