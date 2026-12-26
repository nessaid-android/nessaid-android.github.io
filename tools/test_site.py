"""The checks tools/site.py makes of house_settings.json's messages.

    python -m unittest discover tools

Nothing is written: the settings are handed to the checks, not read from the
file, except in the last test, which reads the file as it stands.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import unittest

# By its path: "site" is a module of Python's own, loaded before any of this.
spec = importlib.util.spec_from_file_location(
    "site_tool", os.path.join(os.path.dirname(os.path.abspath(__file__)), "site.py"))
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

GOOD = {
    "text": {"en": "Two new card games", "de": "Zwei neue Kartenspiele"},
    "button": {"en": "Look", "de": "Ansehen"},
    "intent": {"data": "https://nessaid-android.github.io/"},
}


class Messages(unittest.TestCase):

    def refused(self, saying, **changes):
        message = copy.deepcopy(GOOD)
        for key, value in changes.items():
            if value is None:
                del message[key]
            else:
                message[key] = value
        with self.assertRaises(SystemExit) as stopped:
            site.check_message("message", message)
        self.assertIn(saying, str(stopped.exception))

    def test_a_whole_message_passes(self):
        site.check_message("message", GOOD)

    def test_one_string_is_every_language(self):
        site.check_message("message", dict(GOOD, text="New games", button="Look"))

    def test_the_lines_may_be_as_long_as_the_apps_allow(self):
        site.check_message("message", dict(GOOD, text="x" * 90, button="y" * 24))
        self.refused("1..90", text="x" * 91)
        self.refused("1..24", button={"en": "Look", "de": "y" * 25})

    def test_a_part_left_out(self):
        for key in GOOD:
            self.refused('needs "%s"' % key, **{key: None})

    def test_english_is_needed(self):
        self.refused('needs "en"', text={"de": "Zwei neue Kartenspiele"})

    def test_an_empty_line_or_a_strange_language(self):
        self.refused("1..90", text={"en": "  "})
        self.refused("language 'xx'", button={"en": "Look", "xx": "Look"})

    def test_an_unknown_key(self):
        self.refused("unknown key 'message.title'", title="Hello")
        self.refused("unknown key 'message.intent.package'",
                     intent={"data": GOOD["intent"]["data"], "package": "com.example"})

    def test_where_it_may_lead(self):
        for link in ("market://details?id=com.nessaid.numplus",
                     "https://play.google.com/store/apps/dev?id=1",
                     "https://nessaid-android.github.io/apps/"):
            site.check_message("message", dict(GOOD, intent={"data": link}))
        for link in ("", "https://example.com/", "http://nessaid-android.github.io/",
                     "https://nessaid-android.github.io.example.com/",
                     "https://nessaid-android.github.io@example.com/",
                     "https://play.google.com.example.com/store/", "intent://x#Intent;end",
                     "https://nessaid-android.github.io/a b",
                     "https://nessaid-android.github.io/\\x"):
            self.refused("may lead to", intent={"data": link})


class Settings(unittest.TestCase):
    """The whole file's checks, over a file of the test's own."""

    def read_as(self, settings):
        real = site.read
        site.read = lambda path: (json.dumps(settings)
                                  if path.endswith("house_settings.json") else real(path))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return site.house_settings()
        finally:
            site.read = real

    def test_a_message_and_an_apps_own(self):
        slug = site.catalog_play()[0][0]
        settings = {"message": GOOD, "message_overrides": {slug: GOOD}}
        self.assertEqual(settings, self.read_as(settings))

    def test_an_override_for_an_app_that_is_not_there(self):
        with self.assertRaises(SystemExit) as stopped:
            self.read_as({"message_overrides": {"no-such-app": GOOD}})
        self.assertIn("not a slug", str(stopped.exception))

    def test_an_override_is_checked_too(self):
        slug = site.catalog_play()[0][0]
        with self.assertRaises(SystemExit) as stopped:
            self.read_as({"message_overrides": {slug: {"text": "Only this"}}})
        self.assertIn("message_overrides." + slug, str(stopped.exception))

    def test_the_file_as_it_stands(self):
        with contextlib.redirect_stdout(io.StringIO()):
            site.house_settings()


if __name__ == "__main__":
    unittest.main()
