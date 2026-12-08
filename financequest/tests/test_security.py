import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app
from flask.testing import FlaskClient


class SecurityTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = FlaskClient(self.app)

        self.account = {
            "email": "security@example.com",
            "password": "Password123",
            "display_name": "Security User"
        }

    def test_missing_csrf_token(self):
        response = self.client.post(
            "/api/auth/register", json=self.account
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_csrf_token(self):
        response = self.client.post(
            "/api/auth/register",
            json=self.account,
            headers={"X-CSRF-Token": "invalid-token"}
        )
        self.assertEqual(response.status_code, 403)

    def test_valid_csrf_token(self):
        token = self.client.get("/api/csrf").json["csrf_token"]

        response = self.client.post(
            "/api/auth/register",
            json=self.account,
            headers={"X-CSRF-Token": token}
        )

        self.assertEqual(response.status_code, 201)


if __name__ == "__main__":
    unittest.main()
