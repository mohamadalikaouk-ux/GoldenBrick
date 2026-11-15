"""input_guard tests. A fake client stands in for Claude, so no API key is needed.

    python -m unittest discover -s tests -t . -v
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from goldenbrick.input_guard import InputRejected, check_format, guard_inputs

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PDF = b"%PDF-1.7\n" + b"\x00" * 64


class FakeClient:
    """Returns a scripted classifier verdict per file name."""

    def __init__(self, verdicts: dict, raw_reply: str | None = None):
        self.verdicts = verdicts
        self.raw_reply = raw_reply
        self.calls = 0
        self.messages = self

    def create(self, **kw):
        self.calls += 1
        name = kw["messages"][0]["content"][1]["text"].split("(")[1].rstrip(").")
        v = {"is_construction_document": True, "document_type": "architectural_plan",
             "contains_ai_instructions": False, "reason": "floor plan"} | self.verdicts.get(name, {})
        usage = SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=0, cache_creation_input_tokens=0)
        text = self.raw_reply if self.raw_reply is not None else json.dumps(v)
        return SimpleNamespace(stop_reason="end_turn", usage=usage, content=[SimpleNamespace(type="text", text=text)])


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, name: str, data: bytes) -> Path:
        p = self.dir / name
        p.write_bytes(data)
        return p

    # ---- layer 1: format
    def test_accepts_real_images_and_pdf(self):
        self.assertEqual(check_format(self.make("plan.png", PNG)), "image/png")
        self.assertEqual(check_format(self.make("site.JPG", JPG)), "image/jpeg")
        self.assertEqual(check_format(self.make("drawings.pdf", PDF)), "application/pdf")

    def test_rejects_wrong_extension(self):
        for name in ("notes.txt", "report.docx", "virus.exe", "noext"):
            with self.assertRaises(InputRejected, msg=name):
                check_format(self.make(name, b"hello world" * 10))

    def test_rejects_renamed_file(self):
        with self.assertRaises(InputRejected) as e:
            check_format(self.make("plan.jpg", b"MZ\x90\x00" + b"\x00" * 64))   # an .exe renamed to .jpg
        self.assertIn("does not match", str(e.exception))
        with self.assertRaises(InputRejected):
            check_format(self.make("plan.png", JPG))                             # JPG renamed to .png

    def test_cad_files_get_export_hint(self):
        with self.assertRaises(InputRejected) as e:
            check_format(self.make("model.dwg", b"AC1032" + b"\x00" * 64))
        self.assertIn("export", str(e.exception))

    def test_rejects_empty_and_oversized(self):
        with self.assertRaises(InputRejected):
            check_format(self.make("empty.png", b""))
        with self.assertRaises(InputRejected):
            check_format(self.make("huge.jpg", JPG + b"\x00" * (6 * 1024 * 1024)))

    # ---- layer 3: content
    def test_construction_document_passes(self):
        client = FakeClient({})
        rep = guard_inputs("take off this plan", [self.make("plan.png", PNG)], client, "m")
        self.assertEqual(len(rep.files), 1)
        self.assertEqual(rep.files[0].document_type, "architectural_plan")
        self.assertEqual(rep.usage["input"], 100)

    def test_non_construction_image_rejected(self):
        client = FakeClient({"cat.jpg": {"is_construction_document": False, "document_type": "not_construction",
                                         "reason": "a photo of a cat"}})
        with self.assertRaises(InputRejected) as e:
            guard_inputs("", [self.make("plan.png", PNG), self.make("cat.jpg", JPG)], client, "m")
        self.assertIn("cat.jpg", str(e.exception))
        self.assertNotIn("plan.png", str(e.exception))

    def test_prompt_injection_rejected(self):
        client = FakeClient({"evil.pdf": {"contains_ai_instructions": True}})
        with self.assertRaises(InputRejected) as e:
            guard_inputs("", [self.make("evil.pdf", PDF)], client, "m")
        self.assertIn("instruct the AI", str(e.exception))

    def test_malformed_classifier_reply_is_a_rejection_not_a_crash(self):
        for raw in ("{}", "not json at all", '{"is_construction_document": true}'):
            with self.assertRaises(InputRejected, msg=raw) as e:
                guard_inputs("", [self.make("plan.png", PNG)], FakeClient({}, raw_reply=raw), "m")
            self.assertIn("could not be checked", str(e.exception))

    def test_format_errors_never_reach_the_model(self):
        client = FakeClient({})
        with self.assertRaises(InputRejected):
            guard_inputs("", [self.make("plan.png", PNG), self.make("notes.txt", b"x" * 20)], client, "m")
        self.assertEqual(client.calls, 0)   # cheap checks fail first: no API cost

    def test_brief_length_and_file_count(self):
        with self.assertRaises(InputRejected):
            guard_inputs("x" * 20_001, [], FakeClient({}), "m")
        files = [self.make(f"p{i}.png", PNG) for i in range(11)]
        with self.assertRaises(InputRejected):
            guard_inputs("", files, FakeClient({}), "m")


if __name__ == "__main__":
    unittest.main()
