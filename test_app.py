from app import create_app


def test_index_ok():
    app = create_app("moraviancs.click")
    app.config["TESTING"] = True
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert b"Rebuild in progress" in response.data
    assert b"moraviancs.click" in response.data
