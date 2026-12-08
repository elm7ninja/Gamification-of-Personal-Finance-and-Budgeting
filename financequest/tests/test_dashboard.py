import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app


class DashboardTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = self.app.test_client()

        self.client.post("/api/auth/register", json={
            "email": "dashboard@example.com",
            "password": "Password123",
            "display_name": "Dashboard User"
        })

    def dashboard(self):
        response = self.client.get("/api/dashboard/")
        self.assertEqual(response.status_code, 200)
        return response.json

    def add_transaction(self, kind, amount, category):
        response = self.client.post("/api/transactions/", json={
            "category": category,
            "description": category,
            "amount_cents": amount,
            "kind": kind
        })
        self.assertEqual(response.status_code, 201)

    def test_empty_dashboard(self):
        data = self.dashboard()
        self.assertEqual(data["balance_cents"], 0)
        self.assertEqual(data["monthly_income_cents"], 0)
        self.assertEqual(data["monthly_expenses_cents"], 0)
        self.assertEqual(data["total_savings_cents"], 0)

    def test_income(self):
        self.add_transaction("income", 280000, "Paycheck")
        data = self.dashboard()
        self.assertEqual(data["monthly_income_cents"], 280000)
        self.assertEqual(data["balance_cents"], 280000)

    def test_expenses(self):
        self.add_transaction("income", 280000, "Paycheck")
        self.add_transaction("expense", 44500, "Food")
        data = self.dashboard()
        self.assertEqual(data["monthly_expenses_cents"], 44500)
        self.assertEqual(data["balance_cents"], 235500)

    def test_savings_integration(self):
        self.add_transaction("income", 100000, "Paycheck")

        goal = self.client.post("/api/savings/", json={
            "name": "Emergency Fund",
            "target_cents": 50000
        }).json

        self.client.post(
            f"/api/savings/{goal['id']}/deposit",
            json={"amount_cents": 25000}
        )

        data = self.dashboard()

        self.assertEqual(data["total_savings_cents"], 25000)
        self.assertEqual(data["balance_cents"], 75000)
        self.assertEqual(data["mascot"]["growth_percent"], 50)
        self.assertEqual(data["mascot"]["stage"], 2)

    def test_budget_integration(self):
        self.client.post("/api/budgets/", json={
            "category": "Food",
            "limit_cents": 40000
        })

        self.add_transaction("expense", 32000, "Food")

        data = self.dashboard()

        self.assertEqual(data["budget_limit_cents"], 40000)
        self.assertEqual(data["budget_spent_cents"], 32000)
        self.assertEqual(data["budget_alerts"][0]["level"], "80%")

    def test_recent_transactions(self):
        self.add_transaction("income", 100000, "Paycheck")
        self.add_transaction("expense", 10000, "Food")

        data = self.dashboard()
        self.assertEqual(len(data["recent_transactions"]), 2)

    def test_account_isolation(self):
        self.add_transaction("income", 100000, "Paycheck")

        other = self.app.test_client()
        other.post("/api/auth/register", json={
            "email": "other@example.com",
            "password": "Password123",
            "display_name": "Other User"
        })

        data = other.get("/api/dashboard/").json

        self.assertEqual(data["balance_cents"], 0)
        self.assertEqual(data["recent_transactions"], [])

    def test_database_persistence(self):
        self.add_transaction("income", 100000, "Paycheck")

        restarted_app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        client = restarted_app.test_client()

        response = client.post("/api/auth/login", json={
            "email": "dashboard@example.com",
            "password": "Password123"
        })

        self.assertEqual(response.status_code, 200)

        data = client.get("/api/dashboard/").json
        self.assertEqual(data["balance_cents"], 100000)


if __name__ == "__main__":
    unittest.main()
