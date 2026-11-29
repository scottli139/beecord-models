from __future__ import annotations

import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import parse_spike  # noqa: E402


class SpikeParserTests(unittest.TestCase):
    def write_wav(self, path: Path, seconds: int = 1) -> None:
        with wave.open(str(path), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(16000)
            handle.writeframes(b"\0\0" * 16000 * seconds)

    def test_parse_direct_and_long_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            direct_wav = root / "direct.wav"
            long_wav = root / "long.wav"
            self.write_wav(direct_wav)
            self.write_wav(long_wav, seconds=2)
            direct_output = root / "direct.out"
            direct_output.write_text(
                'recognizer created in 1.2 s\n{"text": "'
                + parse_spike.EXPECTED_TEXT
                + '"}\n',
                encoding="utf-8",
            )
            direct_time = root / "direct.time"
            direct_time.write_text(
                "        1.00 real        0.50 user        0.10 sys\n"
                "  1048576  maximum resident set size\n",
                encoding="utf-8",
            )
            long_output = root / "long.out"
            long_output.write_text("0.500 -- 1.500: 测试\n", encoding="utf-8")
            long_time = root / "long.time"
            long_time.write_text(
                "        2.00 real        1.00 user        0.20 sys\n"
                "  2097152  maximum resident set size\n",
                encoding="utf-8",
            )

            direct = parse_spike.parse_direct(direct_output, direct_time, direct_wav)
            long = parse_spike.parse_long(long_output, long_time, long_wav)
            self.assertTrue(direct["passed"])
            self.assertEqual(direct["peakRssBytes"], 1048576)
            self.assertEqual(direct["loadSeconds"], 1.2)
            self.assertEqual(long["segmentCount"], 1)
            self.assertEqual(long["rtf"], 1.0)


if __name__ == "__main__":
    unittest.main()
