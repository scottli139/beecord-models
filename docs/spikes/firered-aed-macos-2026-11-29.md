# FireRedASR2-AED macOS Spike — 2026-11-29

## Status

- **Apple arm64: conditional pass.** The model loads, recognizes the official sample exactly, and meets the proposed long-audio RTF/RSS/load targets on the GitHub M1 runner.
- **Intel x86_64: functional pass, performance target not met.** Output is correct and deterministic, but cold load and long-audio RTF exceed the proposed targets.
- **Recommendation:** continue P1 on Apple silicon. Keep Intel as an explicitly unsupported or experimental provider until further optimization is measured.

This is a native C API feasibility spike, not a Beecord Studio integration or a product quality acceptance test.

## Reproduction

- Workflow: [macos-spike.yml](../../.github/workflows/macos-spike.yml)
- Run: <https://github.com/scottli139/beecord-models/actions/runs/46259784007>
- Code commit: `683e01559298f657e990685616ef0b687ef0234f`
- Runtime: sherpa-onnx `2.0.3`, CPU provider, two recognition threads, one VAD thread
- Runtime archive: `sherpa-onnx-v2.0.3-osx-universal2-shared-no-tts-lib.tar.bz2`
- Runtime SHA256: `749acfadb36f044c5bb4fb11903a7fde2f8468cb3c183a05bb881326982d3af7`
- Vendored C API header SHA256: `1f738de63a206328253ff471edda96b011fa1bd6f2a028f82967a7761abc2edd`
- Model archive SHA256: `43015b3f1643a5688b4821e8ed323473d38b798c4ec291471fe00df1bcfc4f1c`
- Silero VAD SHA256: `9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6`
- Short sample: model archive `test_wavs/0.wav`, 10.053125 seconds
- Long sample: upstream `lei-jun-test.wav`, 8,716,818 bytes, 272.398125 seconds

The full `shared-no-tts` binary archive reported a GitHub digest that did not match the downloaded bytes on either runner. The spike therefore uses the verified `shared-no-tts-lib` archive and compiles [firered_aed_spike.c](../../scripts/firered_aed_spike.c) against the pinned official C API header.

## Environment

| Runner | Architecture | CPU | macOS |
|---|---|---|---|
| `macos-26` | arm64 | Apple M1 (Virtual) | Darwin 25.6.0 |
| `macos-26-intel` | x86_64 | Intel Core i7-8700B 3.20GHz | Darwin 25.6.0 |

The M1 result is from a GitHub-hosted virtual M1, not the developer's physical M1. A local physical-Mac confirmation remains required before release.

## Method

1. Download and SHA256-verify the runtime, model, and Silero VAD.
2. Compile the C API spike with `-Wall -Wextra -Werror`.
3. Run direct offline recognition on `test_wavs/0.wav` and compare the full text with the official expected output.
4. Run Silero VAD with 512-sample windows, 0.5 threshold, 0.25s minimum speech, 0.5s silence, 20s maximum speech, and a 30s buffer.
5. Decode each completed VAD segment with FireRedASR2-AED greedy search.
6. Measure wall time and peak RSS with macOS `/usr/bin/time -l`.

RTF uses total process wall time divided by audio duration, including model load and VAD. Cold load is the recognizer creation time printed by the direct run.

## Results

| Metric | Apple M1 | Intel i7-8700B | Proposed target |
|---|---:|---:|---:|
| Official sample text | exact match | exact match | exact match |
| Direct total wall time | 17.440s | 52.770s | — |
| Direct cold load | 12.082s | 36.929s | ≤15s |
| Direct peak RSS | 1,840,300,032 B | 1,551,699,968 B | — |
| Long-audio duration | 272.398s | 272.398s | — |
| Long-audio wall time | 77.610s | 170.410s | — |
| Long-audio RTF | **0.2849** | **0.6256** | ≤0.5 |
| Long-audio peak RSS | **1,978,417,152 B** | **1,621,139,456 B** | ≤2GB |
| Long-audio segments | 51 | 51 | >0 |

The M1 long-audio peak RSS is approximately 1.98GB decimal and leaves little margin under the proposed 2GB ceiling. Intel misses both the cold-load and long-audio RTF targets.

## Output consistency

- Direct recognized text on both architectures:
  `昨天是 MONDAY TODAY IS礼拜二 THE DAY AFTER TOMORROW是星期三`
- Long-audio output is byte-for-byte identical across architectures:
  SHA256 `9469d7737a1084b4dece58d7119c27ac657066e65676a6d5bd830ad7ceeb1d33`
- Both runs produced 51 segments with identical boundaries and text.
- First segment: `28.934 -- 36.012: 朋友们晚上好欢迎大家来参加今天晚上的活动谢谢大家`
- Last segment: `268.486 -- 271.404: 我怎么能够把书读得不同凡响呢`

The long-audio text is suitable for regression comparison but has not been scored against an independent reference transcript in this spike.

## Conclusions

1. FireRedASR2-AED INT8 is viable on Apple silicon with the pinned sherpa/ONNX runtime.
2. The official sample validates the model graph, tokens, and C API wiring.
3. M1 meets the proposed performance targets, but memory headroom is narrow.
4. Intel is functional but too slow for the current target; do not promise Intel parity.
5. VAD boundaries and text differ from the documentation example because this run uses two recognition threads and the current Silero asset; architecture does not change the result.
6. Cancellation, app Sandbox, XCFramework packaging, Swift 6 bridging, long-running memory growth, and Beecord recordings remain untested.

## Next gates

- Repeat on the developer's physical M1 and an 8GB memory-pressure scenario.
- Run the authorized 300s bulletin fixture and compare with whisper on identical PCM/VAD windows.
- Measure 30/120-minute memory growth and cancellation latency.
- Prototype Swift/C++ bridging and nested codesign/Sandbox packaging.
- Decide whether Intel is unsupported, experimental, or requires a smaller model.

Raw `metrics.json`, `direct.out`, `long.out`, and `time -l` files are retained in the run artifacts for 30 days.
