"""Детерминированная часть подбора. Статистика воспроизводится из журнала."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import re

from exercises import (
    cases,
    figures,
    numpy_labs,
    pandas_labs,
    torch_labs,
    ml_labs,
    retrieval_labs,
    sql_labs,
)

CARDS = [
    *numpy_labs.TASKS,
    *pandas_labs.TASKS,
    *torch_labs.TASKS,
    *figures.TASKS,
    *cases.TASKS,
    *sql_labs.TASKS,
    *ml_labs.TASKS,
    *retrieval_labs.TASKS,
]
TASKS = {t["id"]: t for t in CARDS}
if len(TASKS) != len(CARDS):
    raise ValueError("Повтор ID задачи")
LABELS = {
    "np.axis": "Сводка по осям",
    "np.mask": "Булевы маски",
    "np.broadcast": "Broadcasting",
    "np.matmul": "Матричное произведение",
    "pd.select": "Фильтрация",
    "pd.groupby": "Агрегации",
    "pd.transform": "Групповые признаки",
    "pd.merge": "Соединение таблиц",
    "torch.shapes": "Размерности",
    "torch.autograd": "Градиенты",
    "torch.mask": "Маскирование",
    "plt.axes": "Оси и подписи",
    "sns.distributions": "Распределения",
    "sns.bars": "Категории",
    "sns.heatmap": "Тепловые карты",
    "nlp.rag": "Поиск для RAG",
    "nlp.pool": "Эмбеддинги текстов",
    "nlp.eval": "Оценка LLM",
    "sql.aggregate": "Агрегации в SQL",
    "sql.join": "Соединения",
    "sql.window": "Оконные функции",
    "ml.split": "Разделение данных",
    "ml.metrics": "Метрики",
    "ml.pipeline": "Предобработка без утечки",
    "rec.recall": "Оценка выдачи",
    "rec.retrieve": "Отбор кандидатов",
}
LIBRARIES = {
    "np": "NumPy",
    "pd": "pandas",
    "torch": "PyTorch",
    "plt": "Matplotlib",
    "sns": "Seaborn",
    "nlp": "LLM / NLP",
    "sql": "SQL",
    "ml": "Классический ML",
    "rec": "RecSys",
}
OPTIONAL = {"sql", "ml", "rec"}
INTRO = ["np-item-scores", "pd-paid-cities", "pd-category-revenue", "torch-btd", "plt-latency"]
INTERVALS = (2, 7, 14, 30)
FINISHED = {"solo", "assisted", "shown", "skipped", "expired"}


def roadmap():
    """Из одного источника показываем карту в приложении и вне его."""
    path = Path(__file__).resolve().parents[1] / "docs" / "skills.md"
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| `\w+\.\w+` \|", line):
            continue
        skill, base, goal, example = [
            part.strip().replace("`", "") for part in line.strip("|").split("|")
        ]
        items.append(
            dict(skill=skill, base=base, goal=goal, example=example, active=skill in LABELS)
        )
    return items


def day(ts):
    return datetime.fromtimestamp(ts).date().toordinal()


def library(skill):
    return LIBRARIES[skill.split(".")[0]]


def profile(history, now):
    """Одна запись на попытку. Запуски и неудачные отправки не дублируют наблюдения."""
    today = day(now)
    skills = {}
    for t in CARDS:
        k = t["skill"]
        skills.setdefault(
            k,
            dict(
                skill=k,
                label=LABELS[k],
                library=library(k),
                seen=[],
                total=0,
                solo=0,
                assisted=0,
                stage=0,
                due=None,
                last_error="",
                last_outcome="",
                last=None,
                level=1,
                variants=0,
            ),
        )
        skills[k]["variants"] += 1
    for a in history:
        if a["outcome"] == "abandoned":
            seen = skills[TASKS[a["task_id"]]["skill"]]["seen"]
            if a["task_id"] not in seen:
                seen.append(a["task_id"])
        if a["outcome"] not in FINISHED:
            continue
        task = TASKS[a["task_id"]]
        s = skills[task["skill"]]
        d = day(a["finished"])
        new = task["id"] not in s["seen"]
        if new:
            s["seen"].append(task["id"])
        s["total"] += 1
        if a["outcome"] == "solo":
            s["solo"] += 1
            if s["stage"] == 0:
                s["stage"] = 1
                s["due"] = d + INTERVALS[0]
            elif d >= s["due"] and d != s["last"]:
                # За досрочную тренировку или повтор знакомого примера интервал не растёт.
                if new:
                    s["stage"] = min(s["stage"] + 1, len(INTERVALS))
                s["due"] = d + INTERVALS[s["stage"] - 1]
            s["level"] = min(3, task["level"] + 1)
        else:
            s["assisted"] += int(a["outcome"] in ("assisted", "shown"))
            s.update(stage=0, due=d + 1, level=max(1, task["level"] - 1))
        s.update(last=d, last_outcome=a["outcome"], last_error=a["error_kind"])
    for s in skills.values():
        s["due_in"] = s["due"] - today if s["due"] is not None else None
    return skills


def memory(history, now):
    return [
        dict(
            skill=TASKS[a["task_id"]]["skill"],
            task_id=a["task_id"],
            days_ago=day(now) - day(a["finished"]),
            outcome=a["outcome"],
            error_kind=a["error_kind"],
            hints=a["hints"],
        )
        for a in history
        if a["outcome"] in FINISHED
    ][-12:]


def candidates(session, history, now):
    """В интервью приоритет новых условий. В практике чередуем проверку и освоение."""
    mode = session["mode"]
    current = [a for a in history if a["session_id"] == session["id"]]
    used = [TASKS[a["task_id"]] for a in current]
    used_ids = {t["id"] for t in used}
    used_skills = {t["skill"] for t in used}
    spent = sum(t["minutes"] for t in used)
    budget = session["minutes"] - spent
    skills = profile(history, now)
    track = session["track"]
    pool = [
        t
        for t in CARDS
        if (t["skill"].startswith("nlp.") == (mode == "case"))
        and t["minutes"] <= budget
        and t["id"] not in used_ids
        and (
            t["skill"].startswith(track + ".")
            if track
            else t["skill"].split(".")[0] not in OPTIONAL
        )
    ]
    if not pool or (mode == "case" and current):
        return [], budget
    # В новом раунде стараемся покрыть несколько библиотек.
    if any(t["skill"] not in used_skills for t in pool):
        pool = [t for t in pool if t["skill"] not in used_skills]
    elif not track:
        return [], budget
    prior = [
        a
        for a in history
        if a["session_id"] != session["id"]
        and TASKS[a["task_id"]]["skill"].split(".")[0] not in OPTIONAL
    ]
    if mode == "practice" and not track and not prior:
        starters = [t for t in pool if t["id"] in INTRO]
        if not starters and len(used) >= len(INTRO):
            return [], budget
        pool = starters or pool
    lib_freq = Counter(library(t["skill"]) for t in used)
    last_seen = {a["task_id"]: a["started"] for a in history}
    ranked = []
    for t in pool:
        s = skills[t["skill"]]
        new = t["id"] not in s["seen"]
        due = s["due_in"] is not None and s["due_in"] <= 0
        if mode == "case":
            reason = "Сквозной кейс по LLM и NLP"
        elif mode == "interview":
            reason = (
                "Новая задача для самостоятельной проверки" if new else "Повтор знакомой задачи"
            )
        elif due:
            reason = "Пора проверить навык на других данных" if new else "Пришло время повторения"
        elif not s["total"]:
            reason = "Первая проверка навыка"
        else:
            reason = "Новая постановка знакомой задачи" if new else "Закрепление на знакомых данных"
        want_review = len(used) % 2 == 0 and mode == "practice"
        priority = 0 if due and want_review else 1 if not s["total"] else 2 if due else 3
        if mode != "practice":
            priority = 0
        if mode == "interview":
            # Зарезервировать новый пример при наличии выбора.
            priority = int(not new)
        order = (
            priority,
            not new,
            lib_freq[library(t["skill"])],
            s["due_in"] if due else 0,
            abs(t["level"] - (2 if mode == "interview" else s["level"])),
            last_seen.get(t["id"], 0),
            INTRO.index(t["id"]) if t["id"] in INTRO else len(INTRO),
        )
        ranked.append(
            (
                order,
                dict(
                    id=t["id"],
                    title=t["title"],
                    skill=t["skill"],
                    minutes=t["minutes"],
                    level=t["level"],
                    reason=reason,
                    due_in=s["due_in"],
                    error_kind=s["last_error"],
                    new=new,
                ),
            )
        )
    ranked.sort(key=lambda item: item[0])
    best = ranked[0][0][:2]
    options = []
    for rank, item in ranked:
        if rank[:2] == best and not any(c["skill"] == item["skill"] for c in options):
            options.append(item)
    return options[:6], budget
