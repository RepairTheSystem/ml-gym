"""SQLite на небольших логах LLM. Схема, примеры и входы проверок имеют один источник."""

_SETUP = """import pandas as pd
import sqlite3

def make_db(*tables):
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA temp_store=MEMORY")
    for (create, insert), rows in zip(_statements, tables, strict=True):
        db.execute(create)
        db.executemany(insert, rows)
    db.commit()
    db.execute("PRAGMA query_only=ON")
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
               sqlite3.SQLITE_RECURSIVE}
    def authorize(action, arg1, arg2, database, source):
        if action in allowed and (arg2 or "").lower() != "load_extension":
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    db.set_authorizer(authorize)
    return db
"""


def _sample(name, fields, rows):
    cells = [fields, *[["NULL" if x is None else str(x) for x in row] for row in rows]]
    widths = [max(map(len, col)) for col in zip(*cells, strict=True)]
    lines = [" | ".join(x.ljust(w) for x, w in zip(row, widths)).rstrip() for row in cells]
    lines.insert(1, "-+-".join("-" * w for w in widths))
    return name + "\n" + "\n".join(lines)


def _task(*, schema, examples, sql, **metadata):
    statements = []
    samples = []
    for (table, columns), rows in zip(schema.items(), examples[0], strict=True):
        fields = [col.split()[0] for col in columns.split(",")]
        params = ", ".join("?" for _ in fields)
        statements.append((f"CREATE TABLE {table} ({columns})", f"INSERT INTO {table} VALUES ({params})"))
        samples.append(_sample(table, fields, rows))
    sql = sql.strip()
    return dict(
        **metadata,
        sql=sql,
        sample="\n\n".join(samples),
        setup=_SETUP + f"\n_statements = {statements!r}",
        signature="solve(db)",
        cases=[f"(make_db{tables!r},)" for tables in examples],
        solution=f'def solve(db):\n    return pd.read_sql_query("""{sql}""", db)',
    )


TASKS = [
    _task(
        id="sql-token-volume",
        skill="sql.aggregate",
        title="Потребление токенов по моделям",
        minutes=6,
        level=1,
        prompt=(
            "В calls одна строка на вызов модели. id — первичный ключ, model — модель, "
            "client — ID клиента, status — 'ok' или 'error', in_tok и out_tok — число "
            "входных и выходных токенов. Учитывай только успешные вызовы. Оставь модели "
            "с минимум двумя разными клиентами среди этих вызовов. Верни model, clients "
            "(число разных клиентов) и tokens (все входные и выходные токены успешных вызовов). "
            "Сортируй по убыванию tokens, при равенстве по model по возрастанию. "
            "В примере останется одна строка (a, 2, 40)."
        ),
        schema={
            "calls": "id INTEGER PRIMARY KEY, model TEXT, client INTEGER, status TEXT, in_tok INTEGER, out_tok INTEGER",
        },
        examples=[
            ([(1, "a", 1, "ok", 20, 10), (2, "b", 1, "ok", 8, 1),
              (3, "a", 2, "ok", 4, 1), (4, "b", 2, "error", 90, 10), (5, "a", 1, "ok", 4, 1)],),
            ([(1, "b", 2, "ok", 2, 3), (2, "a", 1, "ok", 8, 1), (3, "a", 2, "ok", 1, 0),
              (4, "b", 9, "ok", 1, 4), (5, "a", 3, "error", 100, 40),
              (6, "z", 4, "ok", 15, 3), (7, "z", 5, "ok", 4, 0)],),
            ([(1, "a", 1, "ok", 3, 2), (2, "a", 1, "ok", 2, 0), (3, "b", 2, "error", 1, 5)],),
        ],
        sql="""
SELECT model, COUNT(DISTINCT client) AS clients, SUM(in_tok + out_tok) AS tokens
FROM calls
WHERE status = 'ok'
GROUP BY model
HAVING COUNT(DISTINCT client) >= 2
ORDER BY tokens DESC, model ASC
""",
        hints=[
            "Успешность относится к отдельному вызову, а число клиентов — к модели целиком.",
            "Условие по status помести в WHERE, после GROUP BY используй HAVING с COUNT(DISTINCT ...).",
            "Отбор магазинов по числу покупателей — SELECT shop FROM sales GROUP BY shop HAVING COUNT(DISTINCT buyer) >= 5.",
        ],
    ),
    _task(
        id="sql-topic-quality",
        skill="sql.aggregate",
        title="Приёмка ответов по темам",
        minutes=6,
        level=1,
        prompt=(
            "В answers каждая строка — ответ с первичным ключом id и темой topic. "
            "Значение accepted равно 1 для принятого ответа, 0 для отклонённого, NULL "
            "для непроверенного. Верни по всем темам колонки topic, checked (число "
            "проверенных ответов), accept_rate (доля принятых среди проверенных, без "
            "округления). У темы без проверок нужны 0 и NULL. Сортируй по topic по "
            "возрастанию. В примере получатся (chat, 0, NULL) и (faq, 2, 0.5)."
        ),
        schema={"answers": "id INTEGER PRIMARY KEY, topic TEXT, accepted INTEGER"},
        examples=[
            ([(1, "faq", 1), (2, "faq", 0), (3, "chat", None), (4, "faq", None)],),
            ([(9, "b", 0), (7, "b", 1), (4, "b", 1), (2, "a", 0),
              (1, "a", None), (5, "c", 1)],),
            ([(7, "math", None), (8, "math", None), (6, "code", None)],),
        ],
        sql="""
SELECT topic, COUNT(accepted) AS checked, AVG(accepted) AS accept_rate
FROM answers
GROUP BY topic
ORDER BY topic
""",
        hints=[
            "Исключение строк без оценки до группировки приведёт к исчезновению некоторых тем.",
            "COUNT(столбец) и AVG(столбец) пропускают NULL. Среднее бинарной величины равно доле единиц.",
            "Для столбца со значениями 1, NULL, 1, 0 число наблюдений равно 3, среднее равно 2/3.",
        ],
    ),
    _task(
        id="sql-tariffs",
        skill="sql.join",
        title="Счёт за вызовы LLM",
        minutes=8,
        level=2,
        prompt=(
            "В rates первичный ключ model, price_in и price_out задают цены за 1000 "
            "входных и выходных токенов. В calls первичный ключ id, model ссылается "
            "на rates.model, status равен 'ok' или 'error', in_tok и out_tok — объёмы "
            "токенов. Оплачиваются только успешные вызовы. Для каждой модели из rates "
            "верни model, calls_ok (число оплаченных вызовов), cost (стоимость без "
            "округления). Модели без оплат оставь с двумя нулями. Сортируй по model "
            "по возрастанию. В примере ожидаются (a, 2, 3.2), (b, 0, 0) и (c, 0, 0)."
        ),
        schema={
            "rates": "model TEXT PRIMARY KEY, price_in REAL, price_out REAL",
            "calls": "id INTEGER PRIMARY KEY, model TEXT, status TEXT, in_tok INTEGER, out_tok INTEGER",
        },
        examples=[
            ([("a", 2, 4), ("b", 1, 3), ("c", 0.5, 1)],
             [(1, "a", "ok", 1000, 250), (2, "b", "error", 500, 120), (3, "a", "ok", 100, 0)]),
            ([("y", 0.4, 2.5), ("x", 0, 1)],
             [(10, "y", "ok", 120, 80), (12, "x", "ok", 2, 0), (15, "y", "error", 8, 100),
              (21, "y", "ok", 120, 80), (32, "x", "ok", 0, 17)]),
            ([("a", 5, 8), ("b", 9, 11)], []),
        ],
        sql="""
SELECT r.model, COUNT(c.id) AS calls_ok,
       COALESCE(SUM(c.in_tok * r.price_in + c.out_tok * r.price_out) / 1000.0, 0) AS cost
FROM rates AS r
LEFT JOIN calls AS c ON c.model = r.model AND c.status = 'ok'
GROUP BY r.model
ORDER BY r.model
""",
        hints=[
            "Отправная точка — справочник тарифов. У модели могут быть только неудачные вызовы или вообще ни одного.",
            "Оставь все rates через LEFT JOIN. Фильтр успешности добавь в ON. Считай COUNT(c.id) и обработай пустую сумму через COALESCE.",
            "В задаче про клиентов без заказов COALESCE(SUM(o.amount), 0) даёт нулевую выручку, когда в правой таблице нет строк.",
        ],
    ),
    _task(
        id="sql-review",
        skill="sql.join",
        title="Экспертные оценки без перекоса",
        minutes=10,
        level=3,
        prompt=(
            "В answers первичный ключ id, model — автор ответа. В reviews первичный "
            "ключ id, answer_id ссылается на answers.id, score — оценка эксперта или "
            "NULL. У ответа может быть несколько оценок. Сначала усредни известные "
            "оценки каждого ответа. Затем дай каждому оценённому ответу одинаковый вес "
            "в среднем балле модели. Верни model, total (всего ответов), reviewed "
            "(ответов с баллом), mean_score (средний балл без округления либо NULL). "
            "Сохрани все модели из answers и отсортируй по model по возрастанию. "
            "В примере строки (a, 3, 2, 2.5) и (b, 1, 0, NULL)."
        ),
        schema={
            "answers": "id INTEGER PRIMARY KEY, model TEXT",
            "reviews": "id INTEGER PRIMARY KEY, answer_id INTEGER, score REAL",
        },
        examples=[
            ([(1, "a"), (2, "a"), (3, "b"), (4, "a")],
             [(1, 1, 3), (2, 1, 5), (3, 2, 1), (4, 3, None)]),
            ([(8, "b"), (7, "a"), (1, "b")],
             [(3, 8, 0), (4, 7, 3), (5, 7, None), (6, 1, 4), (7, 1, 2), (8, 1, 2)]),
            ([(1, "chat"), (2, "chat"), (5, "faq")], []),
        ],
        sql="""
WITH per_answer AS (
    SELECT answer_id, AVG(score) AS grade
    FROM reviews
    GROUP BY answer_id
)
SELECT a.model, COUNT(*) AS total, COUNT(p.grade) AS reviewed, AVG(p.grade) AS mean_score
FROM answers AS a
LEFT JOIN per_answer AS p ON p.answer_id = a.id
GROUP BY a.model
ORDER BY a.model
""",
        hints=[
            "У ответа с пятью оценками в финальном среднем такой же вес, как у ответа с одной оценкой.",
            "Подготовь CTE с одной строкой на answer_id. Затем LEFT JOIN сохранит ответы без отзывов.",
            "Если у первого объекта баллы 2 и 4, а у второго 5, среднее по объектам равно (3 + 5) / 2 = 4.",
        ],
    ),
    _task(
        id="sql-last",
        skill="sql.window",
        title="Последняя успешная генерация",
        minutes=8,
        level=2,
        prompt=(
            "Таблица runs хранит попытки генерации по одному запросу query_id. "
            "Первичный ключ run_id, finished — целая временная метка, status равен "
            "'ok' или 'error', tokens — длина ответа. Для каждого запроса верни "
            "последний успешный запуск. Если несколько успешных попыток завершились "
            "одновременно, выбери больший run_id. Запросы без успехов пропусти. "
            "Колонки query_id, run_id, tokens. Сортируй по query_id по возрастанию. "
            "В примере получатся (10, 3, 75) и (20, 2, 40)."
        ),
        schema={
            "runs": "run_id INTEGER PRIMARY KEY, query_id INTEGER, finished INTEGER, status TEXT, tokens INTEGER",
        },
        examples=[
            ([(1, 10, 100, "ok", 50), (2, 20, 100, "ok", 40), (3, 10, 100, "ok", 75),
              (4, 10, 101, "error", 8), (5, 30, 103, "error", 0)],),
            ([(99, 8, 1, "ok", 44), (6, 8, 2, "ok", 1), (7, 7, 20, "ok", 13),
              (8, 7, 20, "ok", 9), (11, 7, 22, "error", 4)],),
            ([(1, 15, 99, "error", 1)],),
        ],
        sql="""
WITH ranked AS (
    SELECT query_id, run_id, tokens,
           ROW_NUMBER() OVER (
               PARTITION BY query_id ORDER BY finished DESC, run_id DESC
           ) AS position
    FROM runs
    WHERE status = 'ok'
)
SELECT query_id, run_id, tokens
FROM ranked
WHERE position = 1
ORDER BY query_id
""",
        hints=[
            "Сравнивай только успешные попытки. Самый большой ID может относиться к более раннему времени.",
            "Используй ROW_NUMBER с PARTITION BY query_id. Во внешнем запросе оставь первую строку каждой группы.",
            "Для последнего платежа клиента подходит ROW_NUMBER() OVER (PARTITION BY client ORDER BY paid_at DESC, id DESC).",
        ],
    ),
    _task(
        id="sql-budget",
        skill="sql.window",
        title="Расход токенов после каждого вызова",
        minutes=8,
        level=2,
        prompt=(
            "В calls call_id — первичный ключ, model — модель, tick — целая временная "
            "метка, tokens — расход токенов вызова. Внутри каждой модели обрабатывай "
            "вызовы по возрастанию tick, при равенстве по возрастанию call_id. Верни "
            "по одной строке на вызов с колонками model, call_id, running_tokens "
            "(накопленная сумма по этой модели с учётом текущей строки). Результат "
            "отсортируй по model, tick, call_id по возрастанию. В примере ожидаются "
            "(a, 1, 10), (a, 3, 15), (a, 2, 23), (b, 4, 7)."
        ),
        schema={"calls": "call_id INTEGER PRIMARY KEY, model TEXT, tick INTEGER, tokens INTEGER"},
        examples=[
            ([(1, "a", 2, 10), (2, "a", 3, 8), (3, "a", 2, 5), (4, "b", 1, 7)],),
            ([(5, "z", 4, 0), (6, "z", 2, 50), (3, "b", 1, 3),
              (7, "b", 1, 4), (4, "b", 1, 3), (1, "z", 2, 50)],),
            ([(17, "solo", 5, 900)],),
        ],
        sql="""
SELECT model, call_id,
       SUM(tokens) OVER (
           PARTITION BY model ORDER BY tick, call_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS running_tokens
FROM calls
ORDER BY model, tick, call_id
""",
        hints=[
            "Сохрани исходное число строк. Вызовы с одной меткой времени попадают в сумму последовательно.",
            "Укажи в SUM(...) OVER раздел по модели и порядок по двум полям. Рамка ROWS заканчивается текущей строкой.",
            "Для накопленной суммы по дням подходит SUM(amount) OVER (ORDER BY day ROWS UNBOUNDED PRECEDING), если день уникален.",
        ],
    ),
]
