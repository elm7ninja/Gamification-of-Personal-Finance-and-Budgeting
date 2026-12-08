import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app


class SavingsTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = self.app.test_client()

        self.client.post("/api/auth/register", json={
            "email": "savings@example.com",
            "password": "Password123",
            "display_name": "Savings User"
        })

        self.client.post("/api/transactions/", json={
            "category": "Income",
            "description": "Test monthly income",
            "amount_cents": 280000,
            "kind": "income"
        })

        self.goal = {
            "name": "Emergency Fund",
            "target_cents": 50000
        }

    def create_goal(self):
        return self.client.post(
            "/api/savings/", json=self.goal
        )

    def deposit(self, goal_id, amount):
        return self.client.post(
            f"/api/savings/{goal_id}/deposit",
            json={"amount_cents": amount}
        )

    def test_insufficient_funds(self):
        goal = self.create_goal().json
        response = self.deposit(goal["id"], 300000)

        self.assertEqual(response.status_code, 400)

        goals = self.client.get("/api/savings/").json
        self.assertEqual(goals[0]["saved_cents"], 0)

    def test_duplicate_deposit_request(self):
        goal = self.create_goal().json

        payload = {
            "amount_cents": 10000,
            "request_id": "unique-test-deposit"
        }

        url = f"/api/savings/{goal['id']}/deposit"

        first = self.client.post(url, json=payload)
        second = self.client.post(url, json=payload)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json["saved_cents"], 10000)

        transactions = self.client.get("/api/transactions/").json
        deposits = [t for t in transactions if t["kind"] == "saving"]
        self.assertEqual(len(deposits), 1)

    def test_create_goal(self):
        response = self.create_goal()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["target_cents"], 50000)
        self.assertEqual(response.json["saved_cents"], 0)

    def test_list_goals(self):
        self.create_goal()
        response = self.client.get("/api/savings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)

    def test_invalid_target(self):
        self.goal["target_cents"] = 0
        self.assertEqual(
            self.create_goal().status_code, 400
        )

    def test_empty_name(self):
        self.goal["name"] = ""
        self.assertEqual(
            self.create_goal().status_code, 400
        )

    def test_deposit(self):
        goal = self.create_goal().json
        response = self.deposit(goal["id"], 15000)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["saved_cents"], 15000)
        self.assertEqual(response.json["percent_saved"], 30)
        self.assertEqual(response.json["remaining_cents"], 35000)

    def test_negative_deposit(self):
        goal = self.create_goal().json
        response = self.deposit(goal["id"], -1000)
        self.assertEqual(response.status_code, 400)

        goals = self.client.get("/api/savings/").json
        self.assertEqual(goals[0]["saved_cents"], 0)

    def test_zero_deposit(self):
        goal = self.create_goal().json
        self.assertEqual(
            self.deposit(goal["id"], 0).status_code, 400
        )

    def test_completed_goal(self):
        goal = self.create_goal().json
        response = self.deposit(goal["id"], 50000)

        self.assertEqual(response.json["percent_saved"], 100)
        self.assertEqual(response.json["remaining_cents"], 0)

    def test_transaction_recorded(self):
        goal = self.create_goal().json
        self.deposit(goal["id"], 10000)

        transactions = self.client.get(
            "/api/transactions/"
        ).json

        transactions = [t for t in transactions if t["kind"] == "saving"]
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0]["kind"], "saving")
        self.assertEqual(
            transactions[0]["amount_cents"], 10000
        )

    def test_account_isolation(self):
        goal = self.create_goal().json
        other = self.app.test_client()

        other.post("/api/auth/register", json={
            "email": "other@example.com",
            "password": "Password123",
            "display_name": "Other User"
        })

        self.assertEqual(
            other.get("/api/savings/").json, []
        )

        response = other.post(
            f"/api/savings/{goal['id']}/deposit",
            json={"amount_cents": 10000}
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
