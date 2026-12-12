from fastapi.testclient import TestClient


def test_api_health_reports_ok(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_health_page_shows_database_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert 'data-testid="health-db">OK<' in response.text


def test_dashboard_requires_login(client: TestClient) -> None:
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=/"
