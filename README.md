# beecord-models

Model manifests, provenance, and release tooling for [Beecord Studio](https://github.com/scottli139/beecord).

This repository is maintained by `scottli139`. It is not an official repository of FireRedTeam, k2-fsa, Microsoft, or the original model authors.

## Status

Repository skeleton only. No model binary has been mirrored or published here yet.

The first planned model is the sherpa-onnx INT8 conversion of FireRedASR2-AED:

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
| `.github/workflows/` | Fast validation that never downloads model binaries |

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

The current manifest pins the archive checksum and file sizes. Per-file SHA256 values must be added before the first model release; the `extracted` command deliberately refuses to approve files without them.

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
