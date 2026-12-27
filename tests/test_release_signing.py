"""Rejection-path tests for the pinned release signature verification.

A valid signature cannot be produced here: the release private key exists only
as a GitHub Actions secret. These tests prove the verifier rejects every
malformed or forged manifest, including a well-formed signature made with a
different 3072-bit key, which is the deepest path a test can reach.
"""
import base64
import hashlib
import json
import os
import tempfile
import unittest

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from services.app import release_signing

VERSION = "3.1.3"
FILENAME = "CronusLauncher-3.1.3.exe"
ASSET_BYTES = b"release bytes"


class ReleaseSigningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.asset_path = os.path.join(cls._tmp.name, FILENAME)
        with open(cls.asset_path, "wb") as stream:
            stream.write(ASSET_BYTES)
        cls.digest = hashlib.sha256(ASSET_BYTES).hexdigest()
        cls._foreign_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _manifest(self, **overrides):
        manifest = {
            "schema": 1,
            "product": "CronusLauncher",
            "version": VERSION,
            "filename": FILENAME,
            "sha256": self.digest,
            "signature": base64.b64encode(b"not a signature").decode("ascii"),
        }
        manifest.update(overrides)
        return json.dumps(manifest, sort_keys=True).encode("ascii")

    def _verify(self, data, version=VERSION, filename=FILENAME, path=None):
        return release_signing.verify_signature_manifest(
            path or self.asset_path, data, version, filename
        )

    def test_forged_signature_from_another_key_is_rejected(self):
        message = release_signing._signed_message(VERSION, FILENAME, self.digest)
        signature = self._foreign_key.sign(
            message,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
            hashes.SHA256(),
        )
        data = self._manifest(signature=base64.b64encode(signature).decode("ascii"))
        self.assertFalse(self._verify(data))

    def test_tampered_asset_is_rejected(self):
        tampered = os.path.join(self._tmp.name, "tampered.exe")
        with open(tampered, "wb") as stream:
            stream.write(b"other bytes")
        self.assertFalse(self._verify(self._manifest(), path=tampered))

    def test_missing_asset_is_rejected(self):
        missing = os.path.join(self._tmp.name, "missing.exe")
        self.assertFalse(self._verify(self._manifest(), path=missing))

    def test_oversized_manifest_is_rejected(self):
        data = b"{" + b" " * (16 * 1024)
        self.assertFalse(self._verify(data))

    def test_non_ascii_manifest_is_rejected(self):
        self.assertFalse(self._verify(b'{"product": "\xff"}'))

    def test_invalid_json_is_rejected(self):
        self.assertFalse(self._verify(b"not json"))
        self.assertFalse(self._verify(b"[]"))

    def test_header_mismatches_are_rejected(self):
        self.assertFalse(self._verify(self._manifest(schema=2)))
        self.assertFalse(self._verify(self._manifest(schema=True)))
        self.assertFalse(self._verify(self._manifest(product="Other")))

    def test_version_or_filename_mismatch_is_rejected(self):
        self.assertFalse(self._verify(self._manifest(), version="9.9.9"))
        self.assertFalse(self._verify(self._manifest(), filename="other.exe"))

    def test_malformed_signature_is_rejected(self):
        self.assertFalse(self._verify(self._manifest(signature="!!!")))

    def test_invalid_version_or_filename_argument_is_rejected(self):
        self.assertFalse(self._verify(self._manifest(version="1.2"), version="1.2"))
        self.assertFalse(self._verify(self._manifest(filename="..\\evil.exe"), filename="..\\evil.exe"))

    def test_signed_message_wire_format_is_stable(self):
        self.assertEqual(
            release_signing._signed_message("1.2.3", "a.exe", "0" * 64),
            b"CronusLauncher release v1\x001.2.3\x00a.exe\x00" + b"0" * 64,
        )

    def test_signed_message_rejects_invalid_inputs(self):
        good_digest = "0" * 64
        for version in ("", "1.2", "v1.2.3", "1.2.3 "):
            with self.assertRaises(ValueError):
                release_signing._signed_message(version, "a.exe", good_digest)
        for filename in ("", ".", "..", "a/b.exe", "a\\b.exe", "a\x00b.exe"):
            with self.assertRaises(ValueError):
                release_signing._signed_message("1.2.3", filename, good_digest)
        for digest in ("", "abc", "A" * 64, "g" * 64):
            with self.assertRaises(ValueError):
                release_signing._signed_message("1.2.3", "a.exe", digest)


if __name__ == "__main__":
    unittest.main()
