#!/usr/bin/env python3
"""Validate model manifests and verify downloaded archives or extracted files."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ManifestError(ValueError):
    pass


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"cannot read manifest {path}: {exc}") from exc

    if data.get("schemaVersion") != 1:
        raise ManifestError("schemaVersion must be 1")
    for key in ("id", "displayName", "provider", "license"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ManifestError(f"{key} must be a non-empty string")

    archive = data.get("archive")
    if not isinstance(archive, dict):
        raise ManifestError("archive must be an object")
    if not isinstance(archive.get("filename"), str) or not archive["filename"].strip():
        raise ManifestError("archive.filename must be a non-empty string")
    if Path(archive["filename"]).name != archive["filename"]:
        raise ManifestError("archive.filename must not contain a directory")
    if not isinstance(archive.get("sizeBytes"), int) or archive["sizeBytes"] <= 0:
        raise ManifestError("archive.sizeBytes must be a positive integer")
    if not isinstance(archive.get("sha256"), str) or not SHA256_RE.fullmatch(archive["sha256"]):
        raise ManifestError("archive.sha256 must be a lowercase SHA256 hex digest")
    parsed = urlparse(archive.get("url", ""))
    if parsed.scheme != "https" or not parsed.netloc:
        raise ManifestError("archive.url must be an HTTPS URL")

    files = data.get("files")
    if not isinstance(files, list) or not files:
        raise ManifestError("files must be a non-empty array")
    seen: set[str] = set()
    for entry in files:
        if not isinstance(entry, dict):
            raise ManifestError("each files entry must be an object")
        relative = entry.get("path")
        if not isinstance(relative, str) or not relative.strip():
            raise ManifestError("each file path must be a non-empty string")
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts or path.name != relative:
            raise ManifestError(f"unsafe file path: {relative}")
        if relative in seen:
            raise ManifestError(f"duplicate file path: {relative}")
        seen.add(relative)
        if not isinstance(entry.get("sizeBytes"), int) or entry["sizeBytes"] <= 0:
            raise ManifestError(f"{relative}: sizeBytes must be a positive integer")
        if "sha256" in entry and (
            not isinstance(entry["sha256"], str) or not SHA256_RE.fullmatch(entry["sha256"])
        ):
            raise ManifestError(f"{relative}: sha256 must be a lowercase SHA256 hex digest")

    return data


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_archive(manifest: dict, archive: Path) -> None:
    expected = manifest["archive"]
    if not archive.is_file():
        raise ManifestError(f"archive not found: {archive}")
    actual_size = archive.stat().st_size
    if actual_size != expected["sizeBytes"]:
        raise ManifestError(
            f"archive size mismatch: expected {expected['sizeBytes']}, got {actual_size}"
        )
    actual_sha256 = sha256_file(archive)
    if actual_sha256 != expected["sha256"]:
        raise ManifestError(
            f"archive SHA256 mismatch: expected {expected['sha256']}, got {actual_sha256}"
        )


def verify_extracted(manifest: dict, root: Path) -> None:
    if not root.is_dir():
        raise ManifestError(f"model directory not found: {root}")
    missing = [entry["path"] for entry in manifest["files"] if "sha256" not in entry]
    if missing:
        raise ManifestError(
            "per-file SHA256 values are required before extracted verification: "
            + ", ".join(missing)
        )

    for entry in manifest["files"]:
        path = root / entry["path"]
        if not path.is_file():
            raise ManifestError(f"model file not found: {path}")
        actual_size = path.stat().st_size
        if actual_size != entry["sizeBytes"]:
            raise ManifestError(
                f"{entry['path']}: size mismatch: expected {entry['sizeBytes']}, got {actual_size}"
            )
        actual_sha256 = sha256_file(path)
        if actual_sha256 != entry["sha256"]:
            raise ManifestError(
                f"{entry['path']}: SHA256 mismatch: expected {entry['sha256']}, got {actual_sha256}"
            )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    manifest_parser = subparsers.add_parser("manifest", help="validate manifest structure")
    manifest_parser.add_argument("manifest", type=Path)

    archive_parser = subparsers.add_parser("archive", help="verify an upstream archive")
    archive_parser.add_argument("manifest", type=Path)
    archive_parser.add_argument("--archive", type=Path, required=True)

    extracted_parser = subparsers.add_parser("extracted", help="verify extracted model files")
    extracted_parser.add_argument("manifest", type=Path)
    extracted_parser.add_argument("--root", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        manifest = load_manifest(args.manifest)
        if args.command == "archive":
            verify_archive(manifest, args.archive)
        elif args.command == "extracted":
            verify_extracted(manifest, args.root)
    except ManifestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"OK: {args.command} verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
