# Third-party notices

This repository distributes metadata and tooling only at the skeleton stage. No model binary is currently included.

Third-party components retain their own licenses. The root `LICENSE` applies to original files in this repository and does not relicense third-party models or runtimes.

## FireRedASR2

- Project: FireRedASR2S
- Source: <https://github.com/FireRedTeam/FireRedASR2S>
- Official model: <https://huggingface.co/FireRedTeam/FireRedASR2-AED>
- License recorded by the upstream project and model card: Apache-2.0
- Role: original ASR model and reference implementation

The planned INT8 ONNX package is a third-party conversion published by `csukuangfj2`, not a FireRedTeam-published ONNX model. The conversion revision is pinned in the model manifest.

Before the first model release, this repository must include the exact LICENSE and upstream README shipped with the conversion archive.

## sherpa-onnx

- Project: sherpa-onnx
- Source: <https://github.com/k2-fsa/sherpa-onnx>
- License: Apache-2.0
- Role: ONNX inference runtime and C API used by Beecord

The model manifest pins sherpa-onnx 2.0.3. Runtime binaries are distributed separately from this metadata repository.

## ONNX Runtime

- Project: ONNX Runtime
- Source: <https://github.com/microsoft/onnxruntime>
- License: MIT
- Role: inference engine bundled with sherpa-onnx

Use the ONNX Runtime version bundled with the pinned sherpa-onnx package. Its ThirdPartyNotices file must be preserved in any runtime distribution.

## Silero VAD

- Project: Silero VAD
- Source: <https://github.com/snakers4/silero-vad>
- License: MIT
- Role: planned voice-activity detector used before offline ASR

Silero is not part of the current FireRed model manifest. Its model file, license, and version must be recorded separately before Beecord distributes it.

## Beecord model manifests and scripts

- Maintainer: `scottli139`
- License: Apache-2.0
- Role: original manifests, verification scripts, tests, and documentation in this repository

## Release requirement

A model Release must include:

1. The exact model archive and `SHA256SUMS`.
2. The corresponding model manifest with full per-file SHA256 values.
3. FireRed and conversion-package LICENSE files.
4. Upstream README and attribution information.
5. Runtime and VAD notices for any additional bundled component.

Public availability is not a substitute for license compliance.
