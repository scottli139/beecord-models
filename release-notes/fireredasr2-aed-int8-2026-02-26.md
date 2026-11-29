# FireRedASR2-AED INT8 (2026-02-26)

This release mirrors the sherpa-onnx Chinese/English INT8 conversion of FireRedASR2-AED for Beecord Studio.

## Provenance

- Original model: `FireRedTeam/FireRedASR2-AED`
- Original code: `FireRedTeam/FireRedASR2S`
- Conversion package: `csukuangfj2/sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26`
- Conversion revision: `374cff185e952c40fcf2f6da972a3b6cf340608d`
- Runtime: sherpa-onnx 2.0.3 with its bundled ONNX Runtime
- License recorded by upstream: Apache-2.0

This is a third-party sherpa-onnx conversion, not a FireRedTeam-published ONNX model. The original training-weight revision was not recorded in the available conversion metadata.

The upstream model archive does not contain a license file. This Release includes the Apache-2.0 license from the official FireRedASR2S repository at commit `4e7d9aaf4482a47cec1724807026b9b151926eb5`; its SHA256 is `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`.

## Archive

- File: `sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26.tar.bz2`
- Size: 838,589,068 bytes
- SHA256: `43015b3f1643a5688b4821e8ed323473d38b798c4ec291471fe00df1bcfc4f1c`

The archive is byte-for-byte identical to the upstream sherpa-onnx Release asset. The original 4.4 GB PyTorch weights are not included.

## Model files

| File | Size |
|---|---:|
| `encoder.int8.onnx` | 817,286,833 bytes |
| `decoder.int8.onnx` | 417,291,928 bytes |
| `tokens.txt` | 79,172 bytes |

Input audio must be 16 kHz, 16-bit, mono PCM. Use VAD segmentation before recognition; the recommended maximum speech segment is 20 seconds, below the upstream 60-second limit.

## Verification

Download `SHA256SUMS` and verify the archive before extraction. The accompanying manifest records archive and per-file SHA256 values.

```bash
shasum -a 256 -c SHA256SUMS
python3 scripts/verify_manifest.py archive \
  manifests/fireredasr2-aed-int8-2026-02-26.json \
  --archive sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26.tar.bz2
```

See the repository README and `THIRD_PARTY_NOTICES.md` for usage and redistribution requirements.
