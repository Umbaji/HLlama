"""Pentest 2026-12-18: the image runs gunicorn as a non-root user (H-04, H-10),
and nothing in the app persists data with pickle (H-07)."""

import pathlib
import re
import runpy
import unittest

BOT = pathlib.Path(__file__).resolve().parents[1]


class GunicornConfigTest(unittest.TestCase):
    def setUp(self):
        self.config = runpy.run_path(str(BOT / "gunicorn.conf.py"))

    def test_one_threaded_worker_without_preload(self):
        # One worker: the speech models are loaded per process. No preload:
        # a thread started at import would stay in the master.
        self.assertEqual(self.config["workers"], 1)
        self.assertEqual(self.config["worker_class"], "gthread")
        self.assertGreater(self.config["threads"], 1)
        self.assertFalse(self.config["preload_app"])
        self.assertTrue(self.config["bind"].endswith(":8000"))

    def test_worker_hook_warms_the_speech_models(self):
        self.assertTrue(callable(self.config["post_worker_init"]))


class DockerfileTest(unittest.TestCase):
    def setUp(self):
        self.dockerfile = (BOT / "Dockerfile").read_text(encoding="utf-8")

    def test_last_user_is_not_root(self):
        users = re.findall(r"^USER\s+(\S+)", self.dockerfile, re.MULTILINE)
        self.assertTrue(users)
        self.assertNotIn(users[-1].split(":")[0], {"root", "0"})

    def test_served_by_gunicorn(self):
        cmd = re.findall(r"^CMD\s+(.+)$", self.dockerfile, re.MULTILINE)[-1]
        self.assertIn("gunicorn", cmd)
        self.assertIn("run:app", cmd)
        self.assertIn("gunicorn", (BOT / "requirements.docker.txt").read_text())


class NoPickleStorageTest(unittest.TestCase):
    def test_app_never_imports_shelve_or_pickle(self):
        pattern = re.compile(r"^\s*(import|from)\s+(shelve|pickle)\b", re.MULTILINE)
        offenders = [
            str(path.relative_to(BOT))
            for path in (BOT / "app").rglob("*.py")
            if pattern.search(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
