#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.remi_brain import record_rsi_feedback
from core.rsi_engine import RSIEngine


def load_engine() -> RSIEngine:
    profile = json.loads((ROOT / "agent_profile.json").read_text(encoding="utf-8"))
    policy = profile.get("rsi_policy", {})
    return RSIEngine(
        store_path=policy.get("storage_path", "/home/ramon/REMI_CORE/bunker/rsi_lessons.jsonl"),
        max_iterations=policy.get("max_iterations_per_task", 2),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="REMI RSI operational control")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rec = sub.add_parser("record", help="Record a verified/candidate lesson")
    p_rec.add_argument("--domain", required=True)
    p_rec.add_argument("--context", required=True)
    p_rec.add_argument("--outcome", choices=["ok", "error", "corrected"], default="corrected")
    p_rec.add_argument("--lesson", required=True)
    p_rec.add_argument("--confidence", type=float, default=0.8)
    p_rec.add_argument("--status", choices=["candidate", "verified", "promoted"], default="candidate")

    p_prom = sub.add_parser("promote", help="Promote lessons by context_hash")
    p_prom.add_argument("--hash", required=True, dest="ctx_hash")
    p_prom.add_argument("--status", choices=["candidate", "verified", "promoted"], default="verified")

    p_sum = sub.add_parser("summary", help="Show counts by domain and status")

    args = parser.parse_args()
    engine = load_engine()

    if args.cmd == "record":
        entry = record_rsi_feedback(
            domain=args.domain,
            prompt_text=args.context,
            outcome=args.outcome,
            lesson=args.lesson,
            confidence=args.confidence,
            status=args.status,
        )
        if entry is None:
            print("SKIPPED (disabled or excluded by policy)")
            return 0
        print(f"OK hash={entry.context_hash} status={entry.status}")
        return 0

    if args.cmd == "promote":
        updated = engine.promote_lesson(args.ctx_hash, args.status)
        print(f"Updated={updated} status={args.status}")
        return 0

    if args.cmd == "summary":
        items = engine.load_all()
        counts = {}
        for it in items:
            key = (it.get("domain", "general"), it.get("status", "candidate"))
            counts[key] = counts.get(key, 0) + 1
        print(f"Total={len(items)} store={engine.store_path}")
        for (dom, st), n in sorted(counts.items()):
            print(f"  {dom:<15} {st:<10} {n}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
