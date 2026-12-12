from fastapi.testclient import TestClient


def test_api_login_and_me(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})

    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    assert client.get("/api/auth/me").json()["username"] == "admin"


def test_api_login_wrong_password(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"username": "admin", "password": "nope"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_api_requires_login(client: TestClient) -> None:
    assert client.get("/api/customers").status_code == 401


def test_api_logout(admin: TestClient) -> None:
    admin.post("/api/auth/logout")

    assert admin.get("/api/auth/me").status_code == 401


def test_viewer_cannot_write_via_api(viewer: TestClient) -> None:
    response = viewer.post("/api/customers", json={"name": "X Corp", "email": "x@x.example"})

    assert response.status_code == 403
    assert viewer.get("/api/customers").status_code == 200


def test_page_redirects_to_login_with_next(client: TestClient) -> None:
    response = client.get("/customers?q=acme", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=/customers%3Fq%3Dacme"


def test_login_form_success_redirects_to_next(client: TestClient) -> None:
    response = client.post(
        "/login",
        data={"username": "admin", "password": "admin123", "next": "/vehicles"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/vehicles"


def test_login_form_rejects_external_next(client: TestClient) -> None:
    response = client.post(
        "/login",
        data={"username": "admin", "password": "admin123", "next": "//evil.example"},
        follow_redirects=False,
    )

    assert response.headers["location"] == "/"


def test_login_form_wrong_password_shows_error(client: TestClient) -> None:
    response = client.post("/login", data={"username": "admin", "password": "bad"})

    assert response.status_code == 401
    assert 'data-testid="login-error"' in response.text
    assert "Invalid username or password" in response.text


def test_login_form_empty_fields_show_field_errors(client: TestClient) -> None:
    response = client.post("/login", data={"username": "", "password": ""})

    assert 'data-testid="username-error"' in response.text
    assert 'data-testid="password-error"' in response.text


def test_viewer_gets_403_page_for_admin_pages(viewer: TestClient) -> None:
    response = viewer.get("/customers/new")

    assert response.status_code == 403
    assert "You do not have permission to do this" in response.text


def test_viewer_does_not_see_edit_buttons(viewer: TestClient) -> None:
    html = viewer.get("/customers").text

    assert 'data-testid="customer-row"' in html
    assert 'data-testid="new-customer-button"' not in html
    assert 'data-testid="edit-customer-button"' not in html


def test_test_api_hidden_when_disabled(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.config import Settings
    from app.main import create_app

    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'x.db').as_posix()}", enable_test_api=False
    )
    with TestClient(create_app(settings)) as c:
        assert c.post("/api/test/reset").status_code == 404
