import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app


class APIContractTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.client = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        }).test_client()

    def test_dashboard_requires_authentication(self):
        self.assertEqual(
            self.client.get("/api/dashboard/").status_code, 401
        )

    def test_transactions_require_authentication(self):
        self.assertEqual(
            self.client.get("/api/transactions/").status_code, 401
        )

    def test_budgets_require_authentication(self):
        self.assertEqual(
            self.client.get("/api/budgets/").status_code, 401
        )

    def test_savings_require_authentication(self):
        self.assertEqual(
            self.client.get("/api/savings/").status_code, 401
        )

    def test_mascot_requires_authentication(self):
        self.assertEqual(
            self.client.get("/api/mascot/").status_code, 401
        )


if __name__ == "__main__":
    unittest.main()
