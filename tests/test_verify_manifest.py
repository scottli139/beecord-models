from __future__ import annotations

import copy
import hashlib
import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import prepare_release  # noqa: E402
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


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest_path = ROOT / "manifests" / "fireredasr2-aed-int8-2026-02-26.json"
        self.manifest = verify_manifest.load_manifest(self.manifest_path)

    def write_archive(self, path: Path, entries: list[tuple[str, bytes]]) -> None:
        with tarfile.open(path, mode="w:bz2") as handle:
            for name, payload in entries:
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                handle.addfile(info, io.BytesIO(payload))

    def test_prepare_release_completes_manifest_and_assets(self) -> None:
        data = copy.deepcopy(self.manifest)
        entries: list[tuple[str, bytes]] = []
        for entry in data["files"]:
            payload = entry["path"].encode("utf-8")
            entry["sizeBytes"] = len(payload)
            entries.append((f"model/{entry['path']}", payload))
        entries.extend([
            ("model/README.md", b"upstream readme\n"),
        ])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            license_path = root / "LICENSE"
            license_path.write_bytes(b"Apache License\nVersion 2.0\n")
            archive = root / data["archive"]["filename"]
            self.write_archive(archive, entries)
            data["archive"]["sizeBytes"] = archive.stat().st_size
            data["archive"]["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(data), encoding="utf-8")

            completed = prepare_release.prepare_release(
                manifest_path, archive, root / "assets", license_path
            )
            self.assertEqual(completed["verification"]["level"], "extracted")
            self.assertFalse(completed["verification"]["fileSha256Pending"])
            for name in (
                "SHA256SUMS",
                "MODEL_FILES_SHA256SUMS",
                f"{data['id']}.json",
                "LICENSE",
                "UPSTREAM-README.md",
                "release-metadata.json",
            ):
                self.assertTrue((root / "assets" / name).is_file(), name)

    def test_archive_path_traversal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "malicious.tar.bz2"
            self.write_archive(archive, [("../escape.txt", b"bad")])
            with self.assertRaises(verify_manifest.ManifestError):
                prepare_release.safe_extract(archive, root / "extracted")
            self.assertFalse((root / "escape.txt").exists())


if __name__ == "__main__":
    unittest.main()
