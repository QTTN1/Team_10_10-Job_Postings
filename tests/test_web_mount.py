"""api/app.py serves the built site without hiding the API routes."""
import importlib

from fastapi.testclient import TestClient


def test_site_is_served_and_api_routes_still_win(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text('<html><div id="root"></div></html>')
    monkeypatch.setenv("WEB_DIR", str(tmp_path))

    import api.app as web
    web = importlib.reload(web)  # re-read WEB_DIR and mount the site

    client = TestClient(web.app)
    page = client.get("/")
    assert page.status_code == 200
    assert 'id="root"' in page.text

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
