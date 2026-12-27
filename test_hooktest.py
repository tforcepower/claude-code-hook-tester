import contextlib
import io
import os
import sys
import tempfile
import unittest

import guard_words
import hooktest

PY = sys.executable


def hook(text):
    """A small hook, written to a file for one test."""
    handle, path = tempfile.mkstemp(suffix=".py")
    with os.fdopen(handle, "w") as out:
        out.write(text)
    return path


class Ask(unittest.TestCase):
    def said(self, text, **k):
        path = hook(text)
        try:
            return hooktest.ask([PY, path], "rm notes.txt", **k)
        finally:
            os.unlink(path)

    def test_exit_code_two_blocks(self):
        self.assertEqual(self.said("import sys; sys.exit(2)"), "block")

    def test_no_answer_allows(self):
        self.assertEqual(self.said("pass"), "allow")

    def test_the_json_decision(self):
        for word, want in (("deny", "block"), ("ask", "block"), ("allow", "allow")):
            self.assertEqual(self.said('print(\'{"hookSpecificOutput": {"permissionDecision": "%s"}}\')' % word), want)

    def test_a_crash_is_broken_and_no_block(self):
        self.assertTrue(self.said("raise ValueError").startswith("broken: exit code 1"))

    def test_a_hook_that_hangs(self):
        self.assertEqual(self.said("import time; time.sleep(5)", timeout=0.5), "broken: no answer in time")

    def test_the_hook_gets_the_command_as_text(self):
        self.assertEqual(self.said("import json, sys; sys.exit(2 if json.load(sys.stdin)['tool_input']['command'] == 'rm notes.txt' else 0)"), "block")


class Tables(unittest.TestCase):
    def result(self, guard):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hooktest.main([f"{PY} {guard}"])
        return code, out.getvalue()

    def test_the_numbers_of_the_readme(self):
        code, text = self.result("guard_simple.py")
        self.assertEqual((code, "40 of 64" in text, "GOT THROUGH: 17" in text, "WITHOUT NEED: 7" in text), (1, True, True, True))
        code, text = self.result("guard_words.py")
        self.assertEqual((code, "60 of 64" in text, "GOT THROUGH: 4" in text, "WITHOUT NEED" in text), (1, True, True, False))


class Words(unittest.TestCase):
    def test_a_line_that_cannot_be_read_is_blocked(self):
        self.assertEqual(guard_words.destroys("echo 'no end"), "the command cannot be read")

    def test_appending_and_null_are_no_overwrite(self):
        self.assertIsNone(guard_words.destroys("echo x >> log.txt"))
        self.assertIsNone(guard_words.destroys("ls > /dev/null"))


if __name__ == "__main__":
    unittest.main()
