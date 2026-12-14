"""Дополнительный практикум по поиску текстов и рекомендациям статей."""

TASKS = [
    dict(
        id="rec-doc-topk",
        skill="rec.retrieve",
        title="Подбор фрагментов для ответа",
        minutes=7,
        level=1,
        prompt=(
            "В queries формы (Q, D) и docs формы (N, D) лежат эмбеддинги запросов "
            "и фрагментов справки. Оценка пары — скалярное произведение. Вектор doc_ids "
            "длины N содержит уникальные целые ID фрагментов в порядке строк docs. "
            "Для каждого запроса верни ID лучших k фрагментов по убыванию оценки. При равенстве "
            "выбирай меньший ID. Размерности положительны, 1 ≤ k ≤ N, ответ — массив (Q, k). "
            "В примере у первого запроса два лидера с оценкой 1, у второго — один с оценкой 2. "
            "При k = 2 ожидается [[10, 30], [20, 10]]."
        ),
        setup="import numpy as np",
        signature="solve(queries, docs, doc_ids, k)",
        cases=[
            "(np.eye(2), np.array([[1., 0.], [1., 0.], [0., 2.]]), np.array([30, 10, 20]), 2)",
            "(np.array([[1., 0.]]), np.array([[2., 100.], [1., 0.]]), np.array([8, 5]), 1)",
            "(np.array([[-1.], [0.]]), np.array([[2.], [1.], [1.]]), np.array([2, 7, 4]), 3)",
            "(np.array([[0., 0., 0.]]), np.eye(3), np.array([90, 1, 5]), 1)",
            "(np.array([[-1., 2.]]), np.array([[1., 3.]]), np.array([55]), 1)",
        ],
        solution=(
            "def solve(queries, docs, doc_ids, k):\n"
            "    scores = queries @ docs.T\n"
            "    order = np.lexsort((np.broadcast_to(doc_ids, scores.shape), -scores), axis=1)\n"
            "    return doc_ids[order[:, :k]]"
        ),
        hints=[
            "Сначала получи таблицу оценок «запросы × фрагменты». Номер столбца указывает на позицию в doc_ids.",
            "У np.lexsort последний ключ главный. Отрицательная оценка задаст убывание, а ID разрешит ничьи.",
            "Порядок участников по убыванию очков, затем по возрастанию номера — np.lexsort((numbers, -points)).",
        ],
    ),
    dict(
        id="rec-popular-articles",
        skill="rec.retrieve",
        title="Популярные непрочитанные статьи",
        minutes=9,
        level=2,
        prompt=(
            "В reads одна строка на открытие статьи. Популярность — число уникальных reader_id "
            "у каждой article_id. Для читателя user исключи все статьи, которые он уже открывал. "
            "Кандидаты — только статьи из reads. Верни до k строк DataFrame со столбцами "
            "article_id, readers и индексом от 0. Сначала идут самые популярные, при равенстве "
            "первой идёт статья с меньшим ID. k ≥ 1. Если всё прочитано, сохрани оба столбца "
            "пустой таблицы. В примере читатель 7 уже прочитал статью 8. Ответ [[5, 2], [3, 1]]."
        ),
        setup="import pandas as pd",
        signature="solve(reads, user, k)",
        cases=[
            "(pd.DataFrame(dict(reader_id=[7, 1, 1, 2, 3, 1, 2], article_id=[8, 5, 5, 5, 3, 8, 8])), 7, 2)",
            "(pd.DataFrame(dict(reader_id=[4, 4, 7, 8, 8], article_id=[30, 30, 25, 10, 40])), 100, 2)",
            "(pd.DataFrame(dict(reader_id=[9, 8, 9, 9], article_id=[10, 9, 9, 9])), 9, 4)",
            "(pd.DataFrame(dict(reader_id=[4, 2, 3, 3, 3, 4], article_id=[6, 7, 7, 6, 6, 5]), index=[9, 7, 4, 0, 3, 1]), 4, 5)",
            "(pd.DataFrame(dict(reader_id=[8, 8, 8, 1, 2], article_id=[1, 1, 1, 2, 2])), 3, 1)",
        ],
        solution=(
            "def solve(reads, user, k):\n"
            "    seen = reads.loc[reads.reader_id == user, 'article_id']\n"
            "    pool = reads.loc[~reads.article_id.isin(seen)]\n"
            "    counts = pool.groupby('article_id').reader_id.nunique().reset_index(name='readers')\n"
            "    ranked = counts.sort_values(['readers', 'article_id'], ascending=[False, True])\n"
            "    return ranked.head(k).reset_index(drop=True)"
        ),
        hints=[
            "Сначала получи список прочитанного. Исключить нужно сами статьи, даже если их читали другие люди.",
            "Подойдут isin с отрицанием и группировка с nunique. Проверь, что отбор первых k выполняется после фильтрации.",
            "Для рейтинга авторов по числу разных комментаторов используй logs.groupby('author').user.nunique().reset_index(name='people').",
        ],
    ),
    dict(
        id="rec-fusion",
        skill="rec.retrieve",
        title="Объединение ответов двух поисковиков",
        minutes=10,
        level=3,
        prompt=(
            "Два поисковика вернули одномерные массивы целых ID ответов lexical и dense. "
            "Списки уже упорядочены от лучшего к худшему. Вклад одного списка в оценку "
            "ответа равен 1 / (c + r), где r — позиция первого появления ID с 1. "
            "Пропуски дают нулевой вклад. Повторный ID занимает позицию, но очков не добавляет. "
            "Сложи вклады двух списков. Верни до k разных ID по убыванию суммы, при равенстве "
            "по возрастанию ID. c и k — положительные целые, результат одномерный, может быть пустым. "
            "Для [7, 3, 5] и [5, 3, 4] при c = 1 и k = 3 ожидается [5, 3, 7]."
        ),
        setup="import numpy as np",
        signature="solve(lexical, dense, c, k)",
        cases=[
            "(np.array([7, 3, 5]), np.array([5, 3, 4]), 1, 3)",
            "(np.array([5, 9]), np.array([9, 5]), 60, 1)",
            "(np.array([8, 8, 2, 5]), np.array([2, 1, 8]), 1, 9)",
            "(np.array([1, 1, 8]), np.array([8, 5, 1]), 1, 1)",
            "(np.array([], dtype=int), np.array([99, 4]), 20, 5)",
            "(np.array([], dtype=int), np.array([], dtype=int), 2, 3)",
        ],
        solution=(
            "def solve(lexical, dense, c, k):\n"
            "    scores = {}\n"
            "    for source in (lexical, dense):\n"
            "        seen = set()\n"
            "        for rank, item in enumerate(source, 1):\n"
            "            if item not in seen:\n"
            "                scores[item] = scores.get(item, 0.) + 1 / (c + rank)\n"
            "                seen.add(item)\n"
            "    order = sorted(scores, key=lambda item: (-scores[item], item))\n"
            "    return np.array(order[:k], dtype=int)"
        ),
        hints=[
            "Для каждого ID сложи максимум два слагаемых, по одному на источник. У каждого списка собственные позиции.",
            "Пройди по исходным позициям через enumerate(source, 1). Запоминай уже встреченные ID отдельно для каждого списка.",
            "Если points хранит очки команд, то sorted(points, key=lambda t: (-points[t], t)) упорядочит команды с учётом ничьих.",
        ],
    ),
    dict(
        id="rec-passage-recall",
        skill="rec.recall",
        title="Какие статьи попали в контекст",
        minutes=6,
        level=1,
        prompt=(
            "Поиск вернул отрывки из статей. В ranked лежат ID их статей в порядке выдачи. "
            "Массив relevant содержит ID всех полезных статей, включая отсутствующие в выдаче. "
            "Оба массива одномерные. Верни одно число Recall@k — долю разных полезных статей, "
            "найденных среди первых k отрывков. Повторные отрывки занимают места в контексте, "
            "но засчитывай каждую статью один раз. k ≥ 1 может превышать длину выдачи. "
            "При пустой разметке верни 0. Для [4, 4, 7, 9], relevant = [4, 9] и k = 2 ответ 0.5."
        ),
        setup="import numpy as np",
        signature="solve(ranked, relevant, k)",
        cases=[
            "(np.array([4, 4, 7, 9]), np.array([4, 9]), 2)",
            "(np.array([7, 7, 9]), np.array([7, 9]), 2)",
            "(np.array([5, 8, 1]), np.array([1, 1, 5, 2]), 5)",
            "(np.array([], dtype=int), np.array([2, 3]), 2)",
            "(np.array([3]), np.array([], dtype=int), 1)",
            "(np.array([5, 2, 3]), np.array([2]), 2)",
        ],
        solution=(
            "def solve(ranked, relevant, k):\n"
            "    targets = set(relevant)\n"
            "    return len(targets.intersection(ranked[:k])) / len(targets) if targets else 0."
        ),
        hints=[
            "Сначала ограничь число отрывков. Только после этого убирай повторы статей.",
            "Найди пересечение множества нужных ID с первыми k позициями. Знаменатель — размер множества нужных ID.",
            "Число разных сотрудников, пришедших в оба дня, равно len(set(monday) & set(tuesday)).",
        ],
    ),
    dict(
        id="rec-reader-hit-rate",
        skill="rec.recall",
        title="Одинаковый вес для каждого читателя",
        minutes=8,
        level=2,
        prompt=(
            "В журнале поиска статей log одна строка на запрос. reader_id задаёт читателя. "
            "first_hit — позиция первой полезной статьи с 1. Ноль означает, что поиск ничего "
            "полезного не нашёл. У каждого запроса есть хотя бы одна полезная статья в каталоге. "
            "Верни массив NumPy из двух чисел. Первое — доля запросов с попаданием в первые k позиций. "
            "Второе — среднее таких долей по читателям, где каждый читатель имеет одинаковый вес. "
            "Журнал непустой, k ≥ 1. Для читателей [1, 2, 1, 1] и позиций [1, 0, 2, 5] при k = 2 "
            "ответ [0.5, 1/3]. Не округляй."
        ),
        setup="import numpy as np\nimport pandas as pd",
        signature="solve(log, k)",
        cases=[
            "(pd.DataFrame(dict(reader_id=[1, 2, 1, 1], first_hit=[1, 0, 2, 5])), 2)",
            "(pd.DataFrame(dict(reader_id=['u', 'u', 'u', 'x', 'f'], first_hit=[3, 0, 2, 1, 1]), index=[7, 8, 9, 2, 5]), 1)",
            "(pd.DataFrame(dict(reader_id=[5, 5, 5], first_hit=[1, 10, 2])), 2)",
            "(pd.DataFrame(dict(reader_id=[2, 7], first_hit=[0, 12])), 10)",
            "(pd.DataFrame(dict(reader_id=[1], first_hit=[3])), 3)",
        ],
        solution=(
            "def solve(log, k):\n"
            "    hit = log['first_hit'].between(1, k)\n"
            "    per_reader = hit.groupby(log['reader_id']).mean()\n"
            "    return np.array([hit.mean(), per_reader.mean()])"
        ),
        hints=[
            "Каждый запрос даёт один ноль или единицу. Нулевая позиция всегда даёт промах.",
            "В первом случае посчитай среднее по строкам. Во втором сначала возьми среднее в каждой группе reader_id.",
            "Для среднего балла по школам с равным весом каждой школы можно взять scores.groupby('school').mark.mean().mean().",
        ],
    ),
    dict(
        id="rec-context-budget",
        skill="rec.recall",
        title="Сколько фрагментов оставить для RAG",
        minutes=11,
        level=3,
        prompt=(
            "В ranks формы (Q, N) каждая строка описывает полезные фрагменты одного запроса. "
            "Положительное число — позиция полезного фрагмента с 1. Значение −1 означает, что "
            "полезный фрагмент потерян. Ноль — заполнитель, его исключи из расчёта. "
            "Для каждого k от 1 до limit рассчитай Recall@k каждого запроса и возьми среднее "
            "по запросам с разметкой. В знаменатель запроса входят и потерянные фрагменты. "
            "Запросы без разметки пропусти. Верни наименьшее целое k, при котором среднее "
            "достигло target, либо −1, если цель недостижима или вся разметка пуста. "
            "1 ≤ limit ≤ 100, 0 < target ≤ 1. Для [[1, -1], [3, 0], [0, 0]], limit = 5 "
            "и target = 0.75 ответ 3. При этом k среднее равно (0.5 + 1) / 2."
        ),
        setup="import numpy as np",
        signature="solve(ranks, limit, target)",
        cases=[
            "(np.array([[1, -1], [3, 0], [0, 0]]), 5, 0.75)",
            "(np.array([[1, 3, 4], [1, 0, 0]]), 4, 0.6)",
            "(np.array([[4, 7], [1, -1]]), 3, 0.5)",
            "(np.zeros((3, 2), dtype=int), 1, 0.1)",
            "(np.array([[-1, 0], [2, 0]]), 2, 0.5)",
            "(np.array([[5, 1, 3, 0]]), 5, 1.0)",
        ],
        solution=(
            "def solve(ranks, limit, target):\n"
            "    totals = (ranks != 0).sum(axis=1)\n"
            "    valid = totals > 0\n"
            "    if not valid.any():\n"
            "        return -1\n"
            "    for k in range(1, limit + 1):\n"
            "        hits = ((ranks >= 1) & (ranks <= k)).sum(axis=1)\n"
            "        if (hits[valid] / totals[valid]).mean() >= target:\n"
            "            return k\n"
            "    return -1"
        ),
        hints=[
            "Знаменатель для каждого запроса фиксирован. Строка из одних −1 имеет нулевую полноту и участвует в среднем.",
            "Сосчитай по строкам все ненулевые позиции. Для каждого k отдельно сосчитай попадания в интервал от 1 до k включительно.",
            "Чтобы усреднить доли без пустых групп, можно написать valid = totals > 0, затем (wins[valid] / totals[valid]).mean().",
        ],
    ),
]
