from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class Lesson:
    timestamp: str
    domain: str
    context_hash: str
    outcome: str          # "ok" | "error" | "corrected"
    lesson: str
    confidence: float     # 0.0 - 1.0
    status: str = "candidate"  # "candidate" | "verified" | "promoted"


class RSIEngine:
    """Bounded Recursive Self-Improvement (RSI) store and criterion helper."""

    VALID_STATUSES = ("candidate", "verified", "promoted")

    def __init__(
        self,
        store_path: str = "/home/ramon/REMI_CORE/bunker/rsi_lessons.jsonl",
        max_iterations: int = 2,
    ) -> None:
        self.store_path = Path(store_path).expanduser()
        self.max_iterations = max(1, int(max_iterations))
        self.store_path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def hash_context(context_text: str) -> str:
        return hashlib.sha256(context_text.encode("utf-8")).hexdigest()[:16]

    def record_lesson(
        self,
        domain: str,
        context_hash: str,
        outcome: str,
        lesson: str,
        confidence: float = 0.6,
        status: str = "candidate",
    ) -> Lesson:
        if status not in self.VALID_STATUSES:
            raise ValueError(f"Invalid RSI status: {status}")

        entry = Lesson(
            timestamp=datetime.now(timezone.utc).isoformat(),
            domain=domain.strip() or "general",
            context_hash=context_hash.strip() or "none",
            outcome=outcome.strip() or "ok",
            lesson=" ".join(lesson.split()),
            confidence=max(0.0, min(1.0, float(confidence))),
            status=status,
        )
        with self.store_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")
        return entry

    def load_all(self) -> List[Dict[str, Any]]:
        if not self.store_path.exists():
            return []
        items: List[Dict[str, Any]] = []
        for line in self.store_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return items

    def load_relevant_lessons(
        self,
        domain: str,
        limit: int = 5,
        include_candidates: bool = True,
    ) -> List[Dict[str, Any]]:
        allowed = {"verified", "promoted"}
        if include_candidates:
            allowed.add("candidate")

        matches = [
            item
            for item in self.load_all()
            if item.get("domain") == domain and item.get("status") in allowed
        ]
        status_rank = {"promoted": 3, "verified": 2, "candidate": 1}
        matches.sort(
            key=lambda x: (
                status_rank.get(x.get("status", ""), 0),
                float(x.get("confidence", 0.0)),
                x.get("timestamp", ""),
            ),
            reverse=True,
        )
        return matches[:limit]

    def promote_lesson(self, context_hash: str, target_status: str = "verified") -> int:
        if target_status not in self.VALID_STATUSES:
            raise ValueError(f"Invalid RSI status: {target_status}")
        items = self.load_all()
        updated = 0
        for item in items:
            if item.get("context_hash") == context_hash:
                item["status"] = target_status
                updated += 1
        if updated:
            tmp_path = self.store_path.with_suffix(".jsonl.tmp")
            tmp_path.write_text(
                "\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n",
                encoding="utf-8",
            )
            tmp_path.replace(self.store_path)
        return updated

    def format_prompt_guardrails(
        self,
        domain: str,
        limit: int = 3,
        include_candidates: bool = False,
    ) -> Optional[str]:
        lessons = self.load_relevant_lessons(
            domain=domain,
            limit=limit,
            include_candidates=include_candidates,
        )
        if not lessons:
            return None
        lines = [f"[RSI Criterion - {domain}]"]
        for item in lessons:
            status = item.get("status", "candidate")
            outcome = item.get("outcome", "ok")
            text = item.get("lesson", "")
            lines.append(f"- ({status}/{outcome}) {text}")
        return "\n".join(lines)

