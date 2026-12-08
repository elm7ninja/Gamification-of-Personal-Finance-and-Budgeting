import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app


class BudgetTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = self.app.test_client()

        self.client.post("/api/auth/register", json={
            "email": "budget@example.com",
            "password": "Password123",
            "display_name": "Budget User"
        })

        self.budget = {
            "category": "Food & Dining",
            "limit_cents": 40000,
            "month": "2026-12"
        }

    def create_budget(self):
        return self.client.post(
            "/api/budgets/", json=self.budget
        )

    def add_expense(self, amount, day="2026-12-08"):
        return self.client.post("/api/transactions/", json={
            "category": "Food & Dining",
            "description": "Groceries",
            "amount_cents": amount,
            "kind": "expense",
            "occurred_on": day
        })

    def get_budgets(self):
        return self.client.get(
            "/api/budgets/?month=2026-12"
        ).json

    def get_alerts(self):
        return self.client.get(
            "/api/budgets/alerts?month=2026-12"
        ).json

    def test_create_budget(self):
        response = self.create_budget()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["limit_cents"], 40000)

    def test_update_budget(self):
        self.create_budget()
        self.budget["limit_cents"] = 50000
        self.create_budget()

        budgets = self.get_budgets()
        self.assertEqual(len(budgets), 1)
        self.assertEqual(budgets[0]["limit_cents"], 50000)

    def test_invalid_budget(self):
        self.budget["limit_cents"] = -100
        self.assertEqual(
            self.create_budget().status_code, 400
        )

    def test_spending_calculation(self):
        self.create_budget()
        self.add_expense(18500)

        budget = self.get_budgets()[0]

        self.assertEqual(budget["spent_cents"], 18500)
        self.assertEqual(budget["remaining_cents"], 21500)
        self.assertEqual(budget["percent_used"], 46.25)

    def test_80_percent_alert(self):
        self.create_budget()
        self.add_expense(32000)
        self.assertEqual(self.get_alerts()[0]["level"], "80%")

    def test_100_percent_alert(self):
        self.create_budget()
        self.add_expense(40000)
        self.assertEqual(self.get_alerts()[0]["level"], "100%")

    def test_no_alert_below_threshold(self):
        self.create_budget()
        self.add_expense(10000)
        self.assertEqual(self.get_alerts(), [])

    def test_month_isolation(self):
        self.create_budget()
        self.add_expense(15000, "2026-11-08")
        self.assertEqual(
            self.get_budgets()[0]["spent_cents"], 0
        )

    def test_account_isolation(self):
        self.create_budget()

        other = self.app.test_client()

        other.post("/api/auth/register", json={
            "email": "other@example.com",
            "password": "Password123",
            "display_name": "Other User"
        })

        response = other.get(
            "/api/budgets/?month=2026-12"
        )

        self.assertEqual(response.json, [])


if __name__ == "__main__":
    unittest.main()
