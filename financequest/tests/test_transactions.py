import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import create_app


class TransactionTests(unittest.TestCase):

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(Path(self.tmp.name) / "test.db")
        })

        self.client = self.app.test_client()

        self.client.post("/api/auth/register", json={
            "email": "user@example.com",
            "password": "Password123",
            "display_name": "Test User"
        })

        self.transaction = {
            "category": "Food & Dining",
            "description": "Groceries",
            "amount_cents": 4500,
            "kind": "expense"
        }

    def create_transaction(self):
        return self.client.post(
            "/api/transactions/",
            json=self.transaction
        )

    def test_create_transaction(self):
        response = self.create_transaction()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["amount_cents"], 4500)

    def test_list_transactions(self):
        self.create_transaction()
        response = self.client.get("/api/transactions/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)

    def test_negative_amount(self):
        self.transaction["amount_cents"] = -100
        self.assertEqual(
            self.create_transaction().status_code, 400
        )

    def test_zero_amount(self):
        self.transaction["amount_cents"] = 0
        self.assertEqual(
            self.create_transaction().status_code, 400
        )

    def test_edit_transaction(self):
        item = self.create_transaction().json
        response = self.client.patch(
            f"/api/transactions/{item['id']}",
            json={"amount_cents": 6000}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["amount_cents"], 6000)

    def test_delete_transaction(self):
        item = self.create_transaction().json
        response = self.client.delete(
            f"/api/transactions/{item['id']}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client.get("/api/transactions/").json, []
        )

    def test_filter_transactions(self):
        self.create_transaction()

        self.transaction["category"] = "Transportation"
        self.create_transaction()

        response = self.client.get(
            "/api/transactions/?category=Transportation"
        )

        self.assertEqual(len(response.json), 1)
        self.assertEqual(
            response.json[0]["category"], "Transportation"
        )

    def test_account_isolation(self):
        item = self.create_transaction().json

        other = self.app.test_client()
        other.post("/api/auth/register", json={
            "email": "other@example.com",
            "password": "Password123",
            "display_name": "Other User"
        })

        self.assertEqual(
            other.get("/api/transactions/").json, []
        )

        self.assertEqual(
            other.patch(
                f"/api/transactions/{item['id']}",
                json={"amount_cents": 100}
            ).status_code, 404
        )

        self.assertEqual(
            other.delete(
                f"/api/transactions/{item['id']}"
            ).status_code, 404
        )


if __name__ == "__main__":
    unittest.main()
