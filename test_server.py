"""Run with: python -m unittest -v"""

import json
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import create_server, validate_registration

VALID = {"username": "nguyenvanan", "email": "an@example.com", "password": "demo12345"}


class ValidationTests(unittest.TestCase):
    def test_valid_and_trimmed_fields(self):
        self.assertEqual(validate_registration(VALID), {})
        self.assertEqual(validate_registration({
            **VALID, "username": "  nguyenvanan ", "email": " an@example.com "
        }), {})

    def test_all_invalid_fields_are_reported(self):
        errors = validate_registration({"username": "a!", "email": "sai", "password": "123"})
        self.assertEqual(set(errors), {"username", "email", "password"})

    def test_missing_fields_and_wrong_types(self):
        for data in [{}, {"username": None, "email": [], "password": 12345678}]:
            with self.subTest(data=data):
                self.assertEqual(set(validate_registration(data)), {"username", "email", "password"})

    def test_boundaries(self):
        for field, values in {
            "username": ["ab", "a" * 21, "user-name", "tên"],
            "email": ["a@b", "a b@c.com", "a@@b.com"],
            "password": ["x" * 7, "x" * 129],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertIn(field, validate_registration({**VALID, field: value}))
        for length in [8, 128]:
            self.assertEqual(validate_registration({**VALID, "password": "x" * length}), {})


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(port=0, delay_ms=80)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def post(self, body, path="/api/register"):
        request = Request(self.base + path, data=body,
                          headers={"Content-Type": "application/json"})
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_static_files_and_config(self):
        for path in ["/", "/static/style.css", "/static/app.js", "/api/config"]:
            with self.subTest(path=path), urlopen(self.base + path) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.read())
        with urlopen(self.base + "/api/config") as response:
            self.assertEqual(json.load(response), {"delay_ms": 80})

    def test_valid_registration(self):
        status, body = self.post(json.dumps(VALID).encode())
        self.assertEqual(status, 201)
        self.assertTrue(body["ok"])
        self.assertEqual(body["errors"], {})
        self.assertNotIn("password", body)

    def test_bypassing_client_still_rejected_after_delay(self):
        start = time.perf_counter()
        status, body = self.post(b'{"email":"wrong"}')
        elapsed = (time.perf_counter() - start) * 1000
        self.assertEqual(status, 422)
        self.assertFalse(body["ok"])
        self.assertEqual(len(body["errors"]), 3)
        self.assertGreaterEqual(elapsed, 75)
        self.assertEqual(body["delay_ms"], 80)

    def test_malformed_requests_and_unknown_endpoint(self):
        for payload in [b"invalid-json", b"[]", b"null", b"\xff"]:
            with self.subTest(payload=payload):
                self.assertEqual(self.post(payload)[0], 400)
        self.assertEqual(self.post(b"x" * 4097)[0], 413)
        self.assertEqual(self.post(b"{}", "/missing")[0], 404)


if __name__ == "__main__":
    unittest.main()
