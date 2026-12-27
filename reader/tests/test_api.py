import unittest

from tests.fakes import auth_headers, make_client


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.c = make_client()

    def test_sources_crud(self):
        h = auth_headers(self.c, "ann")
        other = auth_headers(self.c, "zed")
        r = self.c.post("/api/sources", json={"name": "Circe", "language": "es"}, headers=h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.post("/api/sources", json={"name": "Circe"}, headers=h).status_code, 400)
        self.assertEqual(self.c.post("/api/sources", json={"name": " "}, headers=h).status_code, 400)
        self.c.post("/api/vocab/save", json={"item_type": "word", "term": "a", "lemma": "a",
                    "status": "learning", "source": "Severance", "language": "en"}, headers=h)
        items = {s["name"]: s for s in self.c.get("/api/sources/details", headers=h).json()["sources"]}
        self.assertEqual(items["Circe"]["words"], 0)
        self.assertEqual(items["Severance"]["words"], 1)
        self.assertIn("Общее", items)
        self.assertIn("Circe", self.c.get("/api/sources", headers=h).json()["sources"])
        r = self.c.patch("/api/sources/Severance", json={"name": "Sev2"}, headers=h)
        self.assertEqual(r.status_code, 200)
        names = [s["name"] for s in self.c.get("/api/sources/details", headers=h).json()["sources"]]
        self.assertIn("Sev2", names)
        self.assertNotIn("Severance", names)
        self.assertEqual(self.c.patch("/api/sources/Общее", json={"name": "x"}, headers=h).status_code, 400)
        self.assertEqual(self.c.delete("/api/sources/Общее", headers=h).status_code, 400)
        self.assertEqual(self.c.delete("/api/sources/Nope", headers=other).status_code, 404)
        self.assertEqual(self.c.delete("/api/sources/Sev2", headers=h).status_code, 200)
        items = {s["name"]: s for s in self.c.get("/api/sources/details", headers=h).json()["sources"]}
        self.assertEqual(items["Общее"]["words"], 1)
        self.assertNotIn("Sev2", items)
        names = [s["name"] for s in self.c.get("/api/sources/details", headers=other).json()["sources"]]
        self.assertEqual(names, ["Общее"])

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

    def test_api_key_status(self):
        h = auth_headers(self.c)
        self.assertEqual(self.c.get("/api/auth/api-key", headers=h).json(), {"configured": False})
        self.c.post("/api/auth/api-key", json={"api_key": "k"}, headers=h)
        self.assertEqual(self.c.get("/api/auth/api-key", headers=h).json(), {"configured": True})

    def test_lara_settings_and_translate(self):
        h = auth_headers(self.c)
        self.assertEqual(self.c.get("/api/auth/lara", headers=h).json(), {"configured": False})
        r = self.c.post("/api/auth/lara", json={"access_key_id": "id", "access_key_secret": " "}, headers=h)
        self.assertEqual(r.status_code, 400)
        r = self.c.post("/api/auth/lara", json={"access_key_id": "id", "access_key_secret": "s"}, headers=h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.get("/api/auth/lara", headers=h).json(), {"configured": True})
        r = self.c.post("/api/translate", json={"text": "hi"}, headers=h).json()
        self.assertEqual((r["translated_text"], r["engine"]), ("LARA:hi", "lara"))
        self.c.delete("/api/auth/lara", headers=h)
        r = self.c.post("/api/translate", json={"text": "hi"}, headers=h).json()
        self.assertEqual((r["translated_text"], r["engine"]), ("HI", "argos"))

    def test_lara_partial_update_keeps_other_field(self):
        h = auth_headers(self.c)
        self.c.post("/api/auth/lara", json={"access_key_id": "id", "access_key_secret": "good"}, headers=h)
        # меняем только secret на "bad": ID должен остаться прежним
        r = self.c.post("/api/auth/lara", json={"access_key_id": "", "access_key_secret": "bad"}, headers=h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.post("/api/translate", json={"text": "hi"}, headers=h).status_code, 502)
        # меняем только ID: secret ("bad") остаётся
        r = self.c.post("/api/auth/lara", json={"access_key_id": "id2", "access_key_secret": ""}, headers=h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.post("/api/translate", json={"text": "hi"}, headers=h).status_code, 502)

    def test_lara_failure_is_502(self):
        h = auth_headers(self.c)
        self.c.post("/api/auth/lara", json={"access_key_id": "id", "access_key_secret": "bad"}, headers=h)
        r = self.c.post("/api/translate", json={"text": "hi"}, headers=h)
        self.assertEqual(r.status_code, 502)
        self.assertIn("Lara", r.json()["detail"])

    def test_telegram_without_bot_token_is_503(self):
        r = self.c.post("/api/auth/telegram", json={"init_data": "x"})
        self.assertEqual(r.status_code, 503)


if __name__ == "__main__":
    unittest.main()
