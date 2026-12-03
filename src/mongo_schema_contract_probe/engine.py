"""Nested MongoDB JSON schema drift profiler with Rule-of-Three rarity bounds."""

from __future__ import annotations

from typing import Any

from .config import AuditPolicy


def generate_mongo_collection(policy: AuditPolicy) -> list[dict[str, Any]]:
    """Generate deterministic nested documents with rare late-arriving type mutations."""
    policy.validate()
    docs: list[dict[str, Any]] = []
    n = max(300, policy.sample_size * 2)
    for i in range(n):
        # First 200 docs look clean; rare mutations appear after index 220
        tags: Any = {"tier": "gold"}
        amount: Any = 49.95
        if i >= 220 and i % 40 == 0:
            tags = ["gold", "priority"]  # dict -> list polymorphism
        if i >= 230 and i % 55 == 0:
            amount = "49.95"  # float -> string mutation
        docs.append({"_id": i + 1, "metadata": {"tags": tags}, "amount": amount})
    return docs


def profile_paths(docs: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Recursively collect observed Python/JSON types per dotted path."""
    if not docs:
        raise ValueError("docs cannot be empty")
    observed: dict[str, dict[str, int]] = {}

    def walk(obj: Any, prefix: str) -> None:
        if isinstance(obj, dict):
            if prefix:
                observed.setdefault(prefix, {})["object"] = (
                    observed.setdefault(prefix, {}).get("object", 0) + 1
                )
            for k, v in obj.items():
                nxt = f"{prefix}.{k}" if prefix else k
                walk(v, nxt)
        elif isinstance(obj, list):
            observed.setdefault(prefix, {})["array"] = (
                observed.setdefault(prefix, {}).get("array", 0) + 1
            )
        else:
            tname = type(obj).__name__
            observed.setdefault(prefix, {})[tname] = (
                observed.setdefault(prefix, {}).get(tname, 0) + 1
            )

    for d in docs:
        walk(d, "")
    return observed


def compare_sample_vs_full(docs: list[dict[str, Any]], head_n: int = 200) -> dict[str, Any]:
    """Compare Glue-style first-N schema inference against full collection scan."""
    if head_n <= 0 or head_n > len(docs):
        raise ValueError("head_n must be in [1, len(docs)]")
    head_prof = profile_paths(docs[:head_n])
    full_prof = profile_paths(docs)
    head_conflicts = [p for p, t in head_prof.items() if len(t) > 1]
    full_conflicts = [p for p, t in full_prof.items() if len(t) > 1]
    missed_paths = sorted(set(full_conflicts) - set(head_conflicts))
    rarity_bound_pct = round((3.0 / head_n) * 100.0, 2)
    return {
        "total_docs": len(docs),
        "head_sample_docs": head_n,
        "head_conflicts_found": len(head_conflicts),
        "full_conflicts_found": len(full_conflicts),
        "missed_polymorphic_paths": missed_paths,
        "missed_path_count": len(missed_paths),
        "rule_of_three_upper_bound_pct": rarity_bound_pct,
    }


def run_full_audit(policy: AuditPolicy | None = None) -> dict[str, Any]:
    pol = policy or AuditPolicy()
    docs = generate_mongo_collection(pol)
    res = compare_sample_vs_full(docs, head_n=200)
    return {
        "headline_metric_name": "missed_path_count",
        "headline_metric_value": res["missed_path_count"],
        "uncomfortable_finding": (
            f"Sampling the first {res['head_sample_docs']} documents found 0 conflicts "
            f"yet missed {res['missed_path_count']} polymorphic paths that crash Spark."
        ),
        "sample_vs_full": res,
        "resolution_floor_pct": res["rule_of_three_upper_bound_pct"],
    }
