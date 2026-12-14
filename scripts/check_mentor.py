"""One live Codex request with synthetic data. Run manually after signing in."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gymapp.mentor import ask


def main() -> int:
    response = ask(
        "choose",
        {
            "remaining": 8,
            "memory": [{"skill": "pd.select", "outcome": "assisted", "days_ago": 1, "hints": 1}],
            "candidates": [
                {
                    "id": "pd-review-queue",
                    "title": "Ответы LLM для ручной проверки",
                    "skill": "pd.select",
                    "minutes": 5,
                    "level": 2,
                    "reason": "Вчера нужна была подсказка.",
                },
                {
                    "id": "pd-token-cost",
                    "title": "Стоимость токенов по тарифам",
                    "skill": "pd.merge",
                    "minutes": 7,
                    "level": 2,
                    "reason": "Новая тема.",
                },
            ],
        },
    )
    print(response["source"], response["task_id"], response["text"])
    return 0 if response["source"] == "codex" else 1


if __name__ == "__main__":
    raise SystemExit(main())
