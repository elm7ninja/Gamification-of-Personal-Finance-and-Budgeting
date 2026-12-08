import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app
from services.gamification import growth_stage


class MascotTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = self.app.test_client()

        self.client.post("/api/auth/register", json={
            "email": "mascot@example.com",
            "password": "Password123",
            "display_name": "Mascot User"
        })

        self.client.post("/api/transactions/", json={
            "category": "Income",
            "description": "Test monthly income",
            "amount_cents": 280000,
            "kind": "income"
        })

        self.client.post("/api/budgets/", json={
            "category": "Food & Dining",
            "limit_cents": 40000
        })

    def get_mascot(self):
        return self.client.get("/api/mascot/").json

    def test_initial_mascot(self):
        mascot = self.get_mascot()
        self.assertEqual(mascot["stage"], 1)
        self.assertEqual(mascot["xp"], 0)
        self.assertEqual(mascot["growth_percent"], 0)

    def test_rename_mascot(self):
        response = self.client.patch(
            "/api/mascot/", json={"name": "Buddy"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.get_mascot()["name"], "Buddy")

    def test_invalid_name(self):
        response = self.client.patch(
            "/api/mascot/", json={"name": ""}
        )
        self.assertEqual(response.status_code, 400)

    def test_reward_rejected_when_over_budget(self):
        self.client.post("/api/transactions/", json={
            "category": "Food & Dining",
            "description": "Over budget expense",
            "amount_cents": 45000,
            "kind": "expense"
        })

        response = self.client.post("/api/mascot/checkin")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.get_mascot()["xp"], 0)

    def test_daily_checkin(self):
        response = self.client.post("/api/mascot/checkin")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.get_mascot()["xp"], 10)

    def test_duplicate_checkin(self):
        self.client.post("/api/mascot/checkin")
        response = self.client.post("/api/mascot/checkin")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.get_mascot()["xp"], 10)

    def test_growth_thresholds(self):
        for progress, expected in [
            (0, 1), (24, 1), (25, 2),
            (54, 2), (55, 3), (89, 3),
            (90, 4), (100, 4)
        ]:
            self.assertEqual(growth_stage(progress), expected)

    def test_growth_from_savings(self):
        goal = self.client.post("/api/savings/", json={
            "name": "Emergency Fund",
            "target_cents": 50000
        }).json

        self.client.post(
            f"/api/savings/{goal['id']}/deposit",
            json={"amount_cents": 30000}
        )

        mascot = self.get_mascot()

        self.assertEqual(mascot["growth_percent"], 60)
        self.assertEqual(mascot["stage"], 3)

    def test_achievements(self):
        response = self.client.get("/api/masot/achievements".replace(
            "masot", "mascot"
        ))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 6)

        for achievement in response.json:
            self.assertFalse(achievement["unlocked"])

    def test_account_isolation(self):
        self.client.patch(
            "/api/mascot/", json={"name": "Buddy"}
        )
        self.client.post("/api/mascot/checkin")

        other = self.app.test_client()
        other.post("/api/auth/register", json={
            "email": "other@example.com",
            "password": "Password123",
            "display_name": "Other User"
        })

        mascot = other.get("/api/mascot/").json

        self.assertEqual(mascot["xp"], 0)
        self.assertNotEqual(mascot["name"], "Buddy")


if __name__ == "__main__":
    unittest.main()
