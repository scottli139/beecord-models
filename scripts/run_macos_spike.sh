#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 6 ]; then
  echo "usage: $0 <runtime-root> <model-root> <silero-vad> <long-wav> <output-dir> <threads>" >&2
  exit 2
fi

runtime_root="$1"
sherpa_lib="$(find "$runtime_root" -type f -name libsherpa-onnx-c-api.dylib -print -quit)"
if [ -z "$sherpa_lib" ]; then
  echo "libsherpa-onnx-c-api.dylib not found under ${runtime_root}" >&2
  exit 1
fi
lib_dir="$(dirname "$sherpa_lib")"
model_root="$2"
silero_vad="$3"
long_wav="$4"
output_dir="$5"
threads="$6"

mkdir -p "$output_dir"
spike_bin="${output_dir}/firered-aed-spike"
clang -std=c11 -O2 -Wall -Wextra -Werror \
  -I "$(dirname "$0")/vendor" \
  "$(dirname "$0")/firered_aed_spike.c" \
  -L "$lib_dir" -lsherpa-onnx-c-api \
  -Wl,-rpath,"$lib_dir" \
  -o "$spike_bin"

/usr/bin/time -l \
  "$spike_bin" direct \
  "${model_root}/encoder.int8.onnx" \
  "${model_root}/decoder.int8.onnx" \
  "${model_root}/tokens.txt" \
  "$threads" \
  "${model_root}/test_wavs/0.wav" \
  >"${output_dir}/direct.out" 2>"${output_dir}/direct.time"

/usr/bin/time -l \
  "$spike_bin" vad \
  "${model_root}/encoder.int8.onnx" \
  "${model_root}/decoder.int8.onnx" \
  "${model_root}/tokens.txt" \
  "$threads" \
  "$long_wav" \
  "$silero_vad" \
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
