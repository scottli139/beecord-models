from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import verify_manifest  # noqa: E402


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest_path = ROOT / "manifests" / "fireredasr2-aed-int8-2026-02-26.json"
        self.manifest = verify_manifest.load_manifest(self.manifest_path)

    def test_repository_manifest_is_valid(self) -> None:
        self.assertEqual(self.manifest["archive"]["sizeBytes"], 838589068)
        self.assertEqual(len(self.manifest["files"]), 3)

    def test_invalid_archive_digest_is_rejected(self) -> None:
        data = copy.deepcopy(self.manifest)
        data["archive"]["sha256"] = "not-a-digest"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(verify_manifest.ManifestError):
                verify_manifest.load_manifest(path)

    def test_archive_size_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / self.manifest["archive"]["filename"]
            payload = b"beecord-models-test"
            archive.write_bytes(payload)
            data = copy.deepcopy(self.manifest)
            data["archive"]["sizeBytes"] = len(payload)
            data["archive"]["sha256"] = hashlib.sha256(payload).hexdigest()
            verify_manifest.verify_archive(data, archive)

            archive.write_bytes(payload + b"tampered")
            with self.assertRaises(verify_manifest.ManifestError):
                verify_manifest.verify_archive(data, archive)

    def test_extracted_verification_requires_file_digests(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(verify_manifest.ManifestError):
                verify_manifest.verify_extracted(self.manifest, Path(directory))

    def test_extracted_verification_accepts_matching_files(self) -> None:
        data = copy.deepcopy(self.manifest)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for entry in data["files"]:
                payload = entry["path"].encode("utf-8")
                entry["sizeBytes"] = len(payload)
                entry["sha256"] = hashlib.sha256(payload).hexdigest()
                (root / entry["path"]).write_bytes(payload)
            verify_manifest.verify_extracted(data, root)

            first = data["files"][0]
            (root / first["path"]).write_bytes(b"tampered")
            with self.assertRaises(verify_manifest.ManifestError):
                verify_manifest.verify_extracted(data, root)


if __name__ == "__main__":
    unittest.main()
