#!/usr/bin/env python3
"""Verify a model archive and prepare checksum, manifest, and license release assets."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
import tarfile
from pathlib import Path, PurePosixPath

from verify_manifest import ManifestError, load_manifest, sha256_file, verify_archive


def safe_extract(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    root = destination.resolve()
    with tarfile.open(archive, mode="r:bz2") as handle:
        for member in handle.getmembers():
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or ".." in relative.parts or not relative.parts:
                raise ManifestError(f"unsafe archive path: {member.name}")
            if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                raise ManifestError(f"archive links and special files are not allowed: {member.name}")
            target = destination.joinpath(*relative.parts)
            if root not in target.resolve().parents and target.resolve() != root:
                raise ManifestError(f"archive path escapes destination: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                source = handle.extractfile(member)
                if source is None:
                    raise ManifestError(f"cannot read archive member: {member.name}")
                with source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
            else:
                raise ManifestError(f"unsupported archive member: {member.name}")


def prepare_release(
    manifest_path: Path,
    archive: Path,
    output: Path,
    license_override: Path | None = None,
) -> dict:
    manifest = load_manifest(manifest_path)
    verify_archive(manifest, archive)
    if output.exists():
        raise ManifestError(f"output directory already exists: {output}")

    work = output.parent / f".{output.name}-work"
    if work.exists():
        raise ManifestError(f"work directory already exists: {work}")
    try:
        safe_extract(archive, work)
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise
    output.mkdir(parents=True)

    try:
        model_files: list[Path] = []
        for entry in manifest["files"]:
            matches = [path for path in work.rglob(entry["path"]) if path.is_file()]
            if len(matches) != 1:
                raise ManifestError(f"expected exactly one {entry['path']}, found {len(matches)}")
            model_files.append(matches[0])
        parents = {path.parent.resolve() for path in model_files}
        if len(parents) != 1:
            raise ManifestError("model files must share one archive directory")
        model_root = parents.pop()

        completed = copy.deepcopy(manifest)
        file_checksums: list[str] = []
        file_hashes: dict[str, str] = {}
        for entry in completed["files"]:
            path = model_root / entry["path"]
            if not path.is_file():
                raise ManifestError(f"model file not found: {path}")
            actual_size = path.stat().st_size
            if actual_size != entry["sizeBytes"]:
                raise ManifestError(
                    f"{entry['path']}: size mismatch: expected {entry['sizeBytes']}, got {actual_size}"
                )
            digest = sha256_file(path)
            entry["sha256"] = digest
            file_hashes[entry["path"]] = digest
            file_checksums.append(f"{digest}  {entry['path']}")

        if license_override is not None:
            if not license_override.is_file():
                raise ManifestError(f"license file not found: {license_override}")
            license_path = license_override
            license_source = "external"
        else:
            licenses = [
                path for path in work.rglob("*")
                if path.is_file() and path.name.lower().startswith("license")
            ]
            readmes = [path for path in work.rglob("README.md") if path.is_file()]
            if len(licenses) != 1 or len(readmes) != 1:
                file_names = sorted(
                    str(path.relative_to(work)) for path in work.rglob("*") if path.is_file()
                )
                raise ManifestError(
                    f"archive must contain exactly one license file and README.md; "
                    f"found {len(licenses)} license files and {len(readmes)} README.md; "
                    f"files={file_names}"
                )
            license_path = licenses[0]
            license_source = "archive"
        readmes = [path for path in work.rglob("README.md") if path.is_file()]
        if len(readmes) != 1:
            raise ManifestError(f"archive must contain exactly one README.md; found {len(readmes)}")
        readme_path = readmes[0]
        license_text = license_path.read_text(encoding="utf-8")
        if "Apache License" not in license_text or "Version 2.0" not in license_text:
            raise ManifestError("upstream LICENSE is not the expected Apache-2.0 text")

        completed["verification"] = {
            "level": "extracted",
            "fileSha256Pending": False,
        }
        completed_manifest = output / f"{manifest['id']}.json"
        completed_manifest.write_text(
            json.dumps(completed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (output / "SHA256SUMS").write_text(
            f"{manifest['archive']['sha256']}  {archive.name}\n", encoding="utf-8"
        )
        (output / "MODEL_FILES_SHA256SUMS").write_text(
            "\n".join(file_checksums) + "\n", encoding="utf-8"
        )
        shutil.copyfile(license_path, output / "LICENSE")
        shutil.copyfile(readme_path, output / "UPSTREAM-README.md")
        (output / "release-metadata.json").write_text(
            json.dumps(
                {
                    "model": manifest["id"],
                    "archive": manifest["archive"],
                    "fileSha256": file_hashes,
                    "completedManifest": completed_manifest.name,
                    "license": {
                        "source": license_source,
                        "sha256": hashlib.sha256(license_path.read_bytes()).hexdigest(),
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return completed
    finally:
        shutil.rmtree(work, ignore_errors=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--license", type=Path, help="license file to use when the archive omits it")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        completed = prepare_release(args.manifest, args.archive, args.output, args.license)
    except (ManifestError, OSError, tarfile.TarError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"model": completed["id"], "fileSha256": {
        entry["path"]: entry["sha256"] for entry in completed["files"]
    }}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
