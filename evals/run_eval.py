"""Eval harness: score triage against a golden set. Exits non-zero below the
threshold, so it gates CI (see .github/workflows/ci.yml).

    python evals/run_eval.py [--threshold 0.9]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from dag_doctor.triage import diagnose

GOLDEN = Path(__file__).parent / "golden.jsonl"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold", type=float, default=0.9)
    args = parser.parse_args()

    cases = [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip()]
    correct = 0
    for case in cases:
        got = diagnose(case["log"]).category
        ok = got == case["expected"]
        correct += ok
        print(f"{'PASS' if ok else 'FAIL'}  expected={case['expected']:<18} got={got}")

    accuracy = correct / len(cases)
    print(f"\naccuracy {correct}/{len(cases)} = {accuracy:.0%}  (threshold {args.threshold:.0%})")
    return 0 if accuracy >= args.threshold else 1


if __name__ == "__main__":
    raise SystemExit(main())
