import unittest
from app import create_app

class APIScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app({"TESTING": True}).test_client()

    def test_transactions_require_authentication(self):
        result = self.client.get("/api/transactions/")
        self.assertEqual(result.status_code, 401)

    def test_budgets_require_authentication(self):
        result = self.client.get("/api/budgets/")
        self.assertEqual(result.status_code, 401)

    def test_savings_require_authentication(self):
        result = self.client.get("/api/savings/")
        self.assertEqual(result.status_code, 401)

    def test_mascot_requires_authentication(self):
        result = self.client.get("/api/mascot/")
        self.assertEqual(result.status_code, 401)

    def test_api_stubs_are_explicitly_unimplemented(self):
        # Replace these assertions as endpoints become functional.
        for path in ["/api/dashboard/", 
                      ]:
            with self.subTest(path=path):
                result = self.client.get(path)
                self.assertEqual(result.status_code, 501)
                self.assertEqual(result.json["error"], "not_implemented")

if __name__ == "__main__":
    unittest.main()
