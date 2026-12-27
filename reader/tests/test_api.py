import unittest

from tests.fakes import auth_headers, make_client


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.c = make_client()

    def test_register_login_and_duplicates(self):
        r = self.c.post("/api/auth/register", json={"username": "Bob", "password": "pass1234"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["username"], "bob")
        dup = self.c.post("/api/auth/register", json={"username": "bob", "password": "pass1234"})
        self.assertEqual(dup.status_code, 400)
        ok = self.c.post("/api/auth/login", data={"username": "bob", "password": "pass1234"})
        self.assertEqual(ok.status_code, 200)
        bad = self.c.post("/api/auth/login", data={"username": "bob", "password": "nope"})
        self.assertEqual(bad.status_code, 400)

    def test_requires_auth(self):
        self.assertEqual(self.c.get("/api/vocab").status_code, 401)
        r = self.c.get("/api/vocab", headers={"Authorization": "Bearer junk"})
        self.assertEqual(r.status_code, 401)

    def test_vocab_ownership(self):
        a, b = auth_headers(self.c, "alice"), auth_headers(self.c, "bobby")
        item = {"item_type": "word", "term": "casa", "lemma": "casa", "status": "learning"}
        item_id = self.c.post("/api/vocab/save", json=item, headers=a).json()["item_id"]
        self.assertEqual(self.c.patch(f"/api/vocab/{item_id}/status?status=known", headers=b).status_code, 404)
        self.assertEqual(self.c.delete(f"/api/vocab/{item_id}", headers=b).status_code, 404)
        self.assertEqual(self.c.patch(f"/api/vocab/{item_id}/status?status=known", headers=a).status_code, 200)
        self.assertEqual(self.c.delete(f"/api/vocab/{item_id}", headers=a).json(), {"status": "deleted"})

    def test_explain_needs_api_key(self):
        h = auth_headers(self.c)
        self.assertEqual(self.c.post("/api/explain", json={"text": "casa"}, headers=h).status_code, 400)
        self.c.post("/api/auth/api-key", json={"api_key": "k"}, headers=h)
        r = self.c.post("/api/explain", json={"text": "casa"}, headers=h)
        self.assertEqual(r.json(), {"translation": "перевод:casa", "breakdown": "состав"})

    def test_translate_validation(self):
        h = auth_headers(self.c)
        self.assertEqual(self.c.post("/api/translate", json={"text": ""}, headers=h).status_code, 422)
        r = self.c.post("/api/translate", json={"text": "hi"}, headers=h)
        self.assertEqual(r.json()["translated_text"], "HI")

    def test_telegram_without_bot_token_is_503(self):
        r = self.c.post("/api/auth/telegram", json={"init_data": "x"})
        self.assertEqual(r.status_code, 503)


if __name__ == "__main__":
    unittest.main()
