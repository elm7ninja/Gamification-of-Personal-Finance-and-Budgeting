import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app
from services.database import get_db


class AuthenticationTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = self.app.test_client()

        self.account = {
            "email": "test@example.com",
            "password": "TestPassword123",
            "display_name": "Test User"
        }

    def register(self):
        return self.client.post(
            "/api/auth/register", json=self.account
        )

    def test_registration(self):
        self.assertEqual(self.register().status_code, 201)

    def test_duplicate_email(self):
        self.register()
        self.assertEqual(self.register().status_code, 409)

    def test_unauthorized_access(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_current_user(self):
        self.register()
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 200)

    def test_logout(self):
        self.register()
        response = self.client.post("/api/auth/logout")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client.get("/api/auth/me").status_code, 401
        )

    def test_login(self):
        self.register()
        self.client.post("/api/auth/logout")
        response = self.client.post(
            "/api/auth/login", json=self.account
        )
        self.assertEqual(response.status_code, 200)

    def test_invalid_password(self):
        self.register()
        self.client.post("/api/auth/logout")
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": self.account["email"],
                "password": "wrongpassword"
            }
        )
        self.assertEqual(response.status_code, 401)

    def test_password_is_hashed(self):
        self.register()
        with self.app.app_context():
            user = get_db().execute(
                "SELECT password_hash FROM users WHERE email = ?",
                (self.account["email"],)
            ).fetchone()

            self.assertIsNotNone(user)
            self.assertNotEqual(
                user["password_hash"],
                self.account["password"]
            )


if __name__ == "__main__":
    unittest.main()
