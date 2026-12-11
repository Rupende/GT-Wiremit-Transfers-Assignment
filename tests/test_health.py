from unittest.mock import patch

from sqlalchemy.exc import OperationalError


class TestHealth:
    def test_health_ok_when_db_reachable(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.get_json() == {"status": "ok"}

    def test_health_returns_503_when_db_unreachable(self, client):
        with patch("app.routes.db.session.execute",
                   side_effect=OperationalError("stmt", {}, Exception())):
            response = client.get("/health")
        assert response.status_code == 503
        body = response.get_json()
        assert body["error"] == "database_unavailable"

