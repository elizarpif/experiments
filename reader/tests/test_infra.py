import os
import tempfile
import unittest

from src.infra.db import init_db
from src.infra.security import JwtTokenIssuer, Pbkdf2Hasher
from src.infra.sqlite_repositories import SqliteUserRepository, SqliteVocabularyRepository


class InfraTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.dir.name, "t.db")
        init_db(self.db)

    def tearDown(self):
        self.dir.cleanup()

    def test_hasher_and_tokens(self):
        h = Pbkdf2Hasher()
        hashed = h.hash("secret")
        self.assertTrue(h.verify("secret", hashed))
        self.assertFalse(h.verify("other", hashed))
        t = JwtTokenIssuer("k")
        self.assertEqual(t.decode_subject(t.create("bob")), "bob")
        self.assertIsNone(t.decode_subject("garbage"))

    def test_sqlite_vocab_ownership(self):
        users = SqliteUserRepository(self.db)
        users.create("a", "h")
        users.set_api_key("a", "key")
        self.assertEqual(users.get_api_key("a"), "key")
        repo = SqliteVocabularyRepository(self.db)
        i = repo.save_or_update("a", "word", "casas", "casa", "Mi casa.", "learning")
        self.assertFalse(repo.update_status("b", i, "known"))
        self.assertTrue(repo.update_status("a", i, "known"))
        self.assertTrue(repo.append_context_if_exists("a", "casa", "Otra casa.", "es"))
        self.assertEqual(repo.list_items("a", "es", None, None, 20, 0)["total"], 1)
        self.assertFalse(repo.delete("b", i))
        self.assertTrue(repo.delete("a", i))


if __name__ == "__main__":
    unittest.main()
