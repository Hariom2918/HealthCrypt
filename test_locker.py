"""Automated tests for locker_core.py  -  run:  python test_locker.py"""
import os
import tempfile
import unittest

from PIL import Image

import locker_core as core


class LockerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pw = "Hosp!tal#2026"

    def _write(self, name, data):
        p = os.path.join(self.tmp, name)
        with open(p, "wb") as f:
            f.write(data)
        return p

    def test_roundtrip_various_files(self):
        samples = {
            "patient_report.pdf": b"%PDF-1.4\n" + os.urandom(5000),
            "xray.png": os.urandom(12345),
            "notes.txt": "Patient: R. Sharma\nBP 120/80".encode(),
            "empty.docx": b"",
        }
        for name, data in samples.items():
            src = self._write(name, data)
            locked = core.lock_file(src, self.pw)
            with open(locked, "rb") as f:
                blob = f.read()
            self.assertTrue(blob.startswith(core.MAGIC))
            self.assertNotIn(name.encode(), blob)            # filename hidden
            out = core.unlock_file(locked, self.pw)
            with open(out, "rb") as f:
                self.assertEqual(f.read(), data, name)

    def test_same_file_twice_gives_different_ciphertext(self):
        a = core.encrypt_bytes(b"same data", self.pw)
        b = core.encrypt_bytes(b"same data", self.pw)
        self.assertNotEqual(a, b)                             # random salt + IV

    def test_wrong_password_rejected(self):
        blob = core.encrypt_bytes(b"secret", self.pw)
        with self.assertRaises(core.LockerError):
            core.decrypt_bytes(blob, "wrong-password")

    def test_tampered_file_rejected(self):
        blob = bytearray(core.encrypt_bytes(b"secret record" * 10, self.pw))
        blob[60] ^= 0x01                                       # flip one bit
        with self.assertRaises(core.LockerError):
            core.decrypt_bytes(bytes(blob), self.pw)

    def test_not_a_locked_file(self):
        with self.assertRaises(core.LockerError):
            core.decrypt_bytes(b"hello world" * 10, self.pw)

    def test_key_is_256_bit(self):
        k, m = core.derive_keys(self.pw, b"\x00" * 16)
        self.assertEqual(len(k), 32)
        self.assertEqual(len(m), 32)
        self.assertNotEqual(k, m)

    def test_ecb_leaks_pattern_cbc_does_not(self):
        p = core.make_sample_image(os.path.join(self.tmp, "logo.png"))
        _, ecb, cbc, s = core.ecb_vs_cbc_images(Image.open(p))
        self.assertGreater(s["ecb_repeat_pct"], 50)            # many repeated blocks
        self.assertEqual(s["cbc_repeat_pct"], 0)               # none
        self.assertEqual(ecb.size, cbc.size)


if __name__ == "__main__":
    unittest.main(verbosity=2)
