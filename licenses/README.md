# License files

The repository-root [LICENSE](../LICENSE) covers original metadata and tooling in this repository.

No model binary is distributed at the skeleton stage. Before publishing the first model Release, add the exact upstream license files and notices to a versioned directory, for example:

| Component | Required material |
|---|---|
| FireRedASR2-AED conversion package | Official FireRedASR2S Apache-2.0 `LICENSE` from `fireredasr2-aed-int8-2026-02-26/`, plus `UPSTREAM-README.md` from the archive |
| sherpa-onnx runtime | Apache-2.0 license and any bundled NOTICE |
| ONNX Runtime | MIT license and `ThirdPartyNotices.txt` |
| Silero VAD, if bundled separately | MIT license and model-card attribution |

Do not replace upstream license text with a summary. Do not remove copyright or attribution statements. Record the source URL, revision, and SHA256 of each license file in the release manifest.
