import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NF_DIR = ROOT / "evidence" / "nonfunctional"


def p95(values: list[float]) -> float:
    """Nearest-rank 95th percentile (n=30 -> the 29th smallest value)."""
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def summarize(values: list[float]) -> dict:
    return {"n": len(values), "min": min(values), "median": statistics.median(values),
            "p95": p95(values), "max": max(values)}


def save(name: str, data) -> Path:
    NF_DIR.mkdir(parents=True, exist_ok=True)
    path = NF_DIR / name
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path
