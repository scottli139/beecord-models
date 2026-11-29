#!/usr/bin/env python3
"""Parse sherpa-onnx spike output and macOS time -l metrics."""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import wave
from pathlib import Path

EXPECTED_TEXT = "昨天是 MONDAY TODAY IS礼拜二 THE DAY AFTER TOMORROW是星期三"


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def parse_time(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    real_match = re.search(r"^\s*([0-9.]+)\s+real\b", text, re.MULTILINE)
    rss_match = re.search(r"([0-9]+)\s+maximum resident set size", text, re.IGNORECASE)
    if not real_match or not rss_match:
        raise ValueError(f"cannot parse macOS time -l output: {path}")
    return {
        "realSeconds": float(real_match.group(1)),
        "peakRssBytes": int(rss_match.group(1)),
    }


def parse_direct(output: Path, timing: Path, wav: Path) -> dict:
    text = output.read_text(encoding="utf-8", errors="replace")
    text_match = re.search(r'"text"\s*:\s*"([^"]*)"', text)
    load_match = re.search(r"recognizer created in\s+([0-9.]+)\s*s", text, re.IGNORECASE)
    if not text_match:
        raise ValueError("direct recognition text not found")
    duration = wav_duration(wav)
    metrics = parse_time(timing)
    recognized = text_match.group(1)
    return {
        "durationSeconds": duration,
        **metrics,
        "loadSeconds": float(load_match.group(1)) if load_match else None,
        "rtf": metrics["realSeconds"] / duration,
        "text": recognized,
        "expectedText": EXPECTED_TEXT,
        "passed": recognized == EXPECTED_TEXT,
    }


def parse_long(output: Path, timing: Path, wav: Path) -> dict:
    text = output.read_text(encoding="utf-8", errors="replace")
    segments = re.findall(r"^([0-9.]+)\s+--\s+([0-9.]+):\s*(.*)$", text, re.MULTILINE)
    duration = wav_duration(wav)
    metrics = parse_time(timing)
    return {
        "durationSeconds": duration,
        **metrics,
        "rtf": metrics["realSeconds"] / duration,
        "segmentCount": len(segments),
        "firstSegment": segments[0] if segments else None,
        "lastSegment": segments[-1] if segments else None,
    }


def cpu_name() -> str:
    try:
        return subprocess.check_output(
            ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
        ).strip()
    except subprocess.CalledProcessError:
        return platform.processor() or "unknown"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--direct-output", type=Path, required=True)
    parser.add_argument("--direct-time", type=Path, required=True)
    parser.add_argument("--long-output", type=Path, required=True)
    parser.add_argument("--long-time", type=Path, required=True)
    parser.add_argument("--direct-wav", type=Path, required=True)
    parser.add_argument("--long-wav", type=Path, required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    direct = parse_direct(args.direct_output, args.direct_time, args.direct_wav)
    long = parse_long(args.long_output, args.long_time, args.long_wav)
    metrics = {
        "schemaVersion": 1,
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "cpu": cpu_name(),
            "python": platform.python_version(),
        },
        "runtime": {
            "sherpaOnnx": "2.0.3",
            "provider": "cpu",
            "threads": args.threads,
            "vad": "silero",
        },
        "direct": direct,
        "long": long,
    }
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0 if direct["passed"] and long["segmentCount"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
