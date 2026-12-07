"""Rule-based triage for data-pipeline (Airflow-style) task failures.

Pure, dependency-free, and deterministic, so it is unit-testable and reproducible in
CI. The MCP server (server.py) is a thin shell over this function; an optional LLM pass
can enrich the suggestion, but the baseline never needs a key or a network call.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional

# Most-specific signatures first. A category matches if any of its patterns appear in
# the log (case-insensitive); ties break on how many patterns hit.
_RULES: list[tuple[str, list[str], str]] = [
    ("oom",
     ["out of memory", "oomkilled", "exit code 137", "memoryerror", "container killed"],
     "Raise the task's memory/executor limit, or shrink per-task data (smaller partitions, push filters upstream)."),
    ("missing_dependency",
     ["modulenotfounderror", "importerror", "no module named", "command not found"],
     "Pin the missing package in the task's image/environment and rebuild; confirm it is installed where the task actually runs."),
    ("connection",
     ["connection refused", "could not connect", "connection reset", "name or service not known", "timed out connecting"],
     "Check the upstream service is up and reachable; add bounded retries with backoff and an explicit timeout."),
    ("permission",
     ["access denied", "permission denied", "403", "forbidden", "not authorized"],
     "Fix the task's credentials/role with least-privilege access to the specific resource; rotate any expired secret."),
    ("data_quality",
     ["assertionerror", "schema mismatch", "null value", "not-null", "not_null", "dbt test", "expectation failed", "duplicate key"],
     "Treat as a data-quality failure: fix the upstream data or model, and add a test that catches it earlier."),
    ("timeout",
     ["dagrun timeout", "execution timeout", "task exceeded", "deadlineexceeded", "airflowtasktimeout"],
     "Raise the timeout only if the work legitimately grew; otherwise profile the slow step and optimize or parallelize it."),
]

_FALLBACK = ("unknown",
             "No known signature matched. Read the last frame of the traceback and the task's upstream inputs.")


@dataclass
class Diagnosis:
    category: str
    confidence: float          # 0..1
    suggested_fix: str
    evidence: list[str]        # the substrings that matched

    def to_dict(self) -> dict:
        return asdict(self)


def diagnose(log: str) -> Diagnosis:
    """Classify a failed task from its log text. Deterministic and case-insensitive."""
    text = (log or "").lower()
    best: Optional[tuple[str, float, str, list[str]]] = None
    for category, patterns, fix in _RULES:
        hits = [p for p in patterns if p in text]
        if not hits:
            continue
        score = len(hits) / len(patterns)
        if best is None or score > best[1]:
            best = (category, score, fix, hits)
    if best is None:
        return Diagnosis(_FALLBACK[0], 0.0, _FALLBACK[1], [])
    category, score, fix, hits = best
    confidence = round(min(1.0, 0.6 + 0.4 * score), 3)   # presence is the signal; scale modestly
    return Diagnosis(category, confidence, fix, hits)
