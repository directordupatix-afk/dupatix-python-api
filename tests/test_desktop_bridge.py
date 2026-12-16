import unittest
from fastapi.testclient import TestClient
from desktop_bridge.app import app

class Tests(unittest.TestCase):
    def setUp(self): self.client = TestClient(app)
    def test_health_fail_closed(self):
        r=self.client.get("/health")
        self.assertEqual(r.status_code,200)
        self.assertFalse(r.json()["signingEnabled"])
    def test_no_signing_route(self):
        self.assertEqual(self.client.post("/sign",json={}).status_code,405)
    def test_reject_foreign_origin(self):
        self.assertEqual(self.client.get("/health",headers={"Origin":"https://evil.example"}).status_code,403)
    def test_no_cors_exposure(self):
        self.assertNotIn("access-control-allow-origin",self.client.get("/health").headers)
    def test_host_restriction(self):
        self.assertEqual(self.client.get("/health",headers={"Host":"evil.example"}).status_code,403)

if __name__ == "__main__": unittest.main()
