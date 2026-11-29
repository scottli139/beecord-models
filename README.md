# beecord-models

Model manifests, provenance, and release tooling for [Beecord Studio](https://github.com/scottli139/beecord).

This repository is maintained by `scottli139`. It is not an official repository of FireRedTeam, k2-fsa, Microsoft, or the original model authors.

## Status

The first model Release is published: [FireRedASR2-AED INT8 (2026-02-26)](https://github.com/scottli139/beecord-models/releases/tag/beecord-models-2026.02.26).

No model binary is stored in Git or Git LFS. The Release contains the fixed archive, archive and per-file checksums, the completed manifest, the official FireRed license, and the upstream README.

The first macOS feasibility spike is recorded in [docs/spikes/firered-aed-macos-2026-11-29.md](docs/spikes/firered-aed-macos-2026-11-29.md): Apple M1 meets the proposed targets; Intel is functional but misses the load and RTF targets.

The first published model is the sherpa-onnx INT8 conversion of FireRedASR2-AED:

| Item | Value |
|---|---|
| Model | FireRedASR2-AED, Chinese/English INT8 |
| Conversion package | `csukuangfj2/sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26` |
| Conversion revision | `374cff185e952c40fcf2f6da972a3b6cf340608d` |
| Upstream archive size | 838,589,068 bytes |
| Upstream archive SHA256 | `43015b3f1643a5688b4821e8ed323473d38b798c4ec291471fe00df1bcfc4f1c` |
| Runtime | sherpa-onnx 2.0.3 with its bundled ONNX Runtime |

The upstream archive is available from the [sherpa-onnx release](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26.tar.bz2).

## Distribution policy

- Git stores only manifests, licenses, notices, documentation, and scripts.
- Model binaries are published as fixed-name GitHub Release assets.
- Git LFS is not used for model distribution.
- Clients must verify the archive and extracted files against the manifest.
- A missing or mismatched checksum is a hard failure.
- The upstream FireRed PyTorch weights are not redistributed by this project.

GitHub Release assets are limited to 2 GiB per file. The planned 839 MB archive is below that limit. Release assets can be replaced or deleted, so the checksum and upstream fallback are mandatory.

## Layout

| Path | Purpose |
|---|---|
| `manifests/` | Versioned model manifests consumed by Beecord and CI |
| `scripts/` | Dependency-free manifest and checksum verification tools |
| `tests/` | Unit tests for the verification tools |
| `licenses/` | License files and redistribution checklist |
| `release-notes/` | Versioned GitHub Release notes |
| `docs/spikes/` | Reproducible model and platform feasibility reports |
| `.github/workflows/` | Fast validation and manual CI-driven model publication |

## Verify a manifest

Python 3.11 or newer is required. No third-party packages are needed.

```bash
python3 scripts/verify_manifest.py manifest manifests/fireredasr2-aed-int8-2026-02-26.json
python3 -m unittest discover -s tests -v
```

Verify a downloaded upstream archive:

```bash
python3 scripts/verify_manifest.py archive \
  manifests/fireredasr2-aed-int8-2026-02-26.json \
  --archive /path/to/sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26.tar.bz2
```

Verify an extracted model directory:

```bash
python3 scripts/verify_manifest.py extracted \
  manifests/fireredasr2-aed-int8-2026-02-26.json \
  --root /path/to/extracted-model
```

The manifest pins the archive checksum, file sizes, and full per-file SHA256 values. The `extracted` command refuses to approve files when any required digest is missing.

## Before publishing a model

1. Confirm the upstream model and conversion licenses permit redistribution.
2. Preserve copyright, attribution, LICENSE, and NOTICE files.
3. Pin the conversion revision and record the conversion/runtime versions.
4. Add full per-file SHA256 values to the manifest.
5. Download from the recorded upstream URL and verify the archive checksum.
6. Extract safely and verify every model file.
7. Publish `SHA256SUMS`, the manifest, licenses, and upstream README with the Release.
8. Run a clean-machine download and inference smoke test.
9. Confirm that no personal recordings, transcripts, credentials, or private paths are included.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [licenses/README.md](licenses/README.md).

## License

Original files in this repository are licensed under [Apache-2.0](LICENSE). Third-party models and runtime components retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
