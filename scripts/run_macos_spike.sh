#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 6 ]; then
  echo "usage: $0 <runtime-root> <model-root> <silero-vad> <long-wav> <output-dir> <threads>" >&2
  exit 2
fi

runtime_root="$1"
model_root="$2"
silero_vad="$3"
long_wav="$4"
output_dir="$5"
threads="$6"

offline_bin="$(find "$runtime_root" -type f -name sherpa-onnx-offline -print -quit)"
vad_bin="$(find "$runtime_root" -type f -name sherpa-onnx-vad-with-offline-asr -print -quit)"
if [ -z "$offline_bin" ] || [ -z "$vad_bin" ]; then
  echo "sherpa-onnx-offline or sherpa-onnx-vad-with-offline-asr not found" >&2
  exit 1
fi
chmod +x "$offline_bin" "$vad_bin"
mkdir -p "$output_dir"

common_args=(
  "--fire-red-asr-encoder=${model_root}/encoder.int8.onnx"
  "--fire-red-asr-decoder=${model_root}/decoder.int8.onnx"
  "--tokens=${model_root}/tokens.txt"
  "--num-threads=${threads}"
)

/usr/bin/time -l \
  "$offline_bin" "${common_args[@]}" "${model_root}/test_wavs/0.wav" \
  >"${output_dir}/direct.out" 2>"${output_dir}/direct.time"

/usr/bin/time -l \
  "$vad_bin" "${common_args[@]}" "--silero-vad-model=${silero_vad}" "$long_wav" \
  >"${output_dir}/long.out" 2>"${output_dir}/long.time"

python3 "$(dirname "$0")/parse_spike.py" \
  --direct-output "${output_dir}/direct.out" \
  --direct-time "${output_dir}/direct.time" \
  --long-output "${output_dir}/long.out" \
  --long-time "${output_dir}/long.time" \
  --direct-wav "${model_root}/test_wavs/0.wav" \
  --long-wav "$long_wav" \
  --threads "$threads" \
  --output "${output_dir}/metrics.json"
