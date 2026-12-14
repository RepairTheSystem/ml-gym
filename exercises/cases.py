"""Недельные практикумы с одной сквозной постановкой и несколькими этапами."""

TASKS = [
    dict(
        id="case-rag",
        skill="nlp.rag",
        title="Поиск для базы знаний",
        minutes=32,
        level=3,
        setup="import numpy as np",
        signature="solve(queries, docs, relevant, k)",
        prompt=(
            "Ты проверяешь поиск фрагментов для RAG. Даны матрицы запросов queries [Q,D] "
            "и документов docs [N,D], булева разметка relevant [Q,N] и целое k от 1 до N.\n"
            "1. Посчитай косинусные сходства. Сходство с нулевым вектором считай нулевым.\n"
            "2. Для каждого запроса возьми k лучших документов. При равенстве лучше меньший индекс.\n"
            "3. Верни массив NumPy из трёх чисел в порядке [средний Recall@k, HitRate@k, число исключённых]. "
            "Recall запроса — доля найденных среди всех его релевантных документов. Hit — найден хотя бы один. "
            "Исключи запросы без релевантных документов из обоих средних. Если исключены все, средние равны 0.\n"
            "В примере в топ-1 найден один из двух нужных документов первого запроса. Второй запрос исключён. Ответ [0.5, 1, 1]."
        ),
        cases=[
            "(np.eye(2), np.array([[2.,0.],[0.,1.],[1.,1.]]), np.array([[1,0,1],[0,0,0]],bool), 1)",
            "(np.array([[0.,0.],[1.,1.],[-1.,0.]]), np.array([[0.,0.],[7.,7.],[8.,8.],[1.,0.]]), np.array([[0,1,0,0],[0,1,1,1],[1,0,0,0]],bool), 2)",
            "(np.eye(3), np.eye(3), np.zeros((3,3),bool), 2)",
            "(np.array([[1.,0.],[0.,1.]]), np.array([[100.,80.],[1.,0.],[0.,1.]]), np.array([[0,1,0],[1,0,0]],bool), 1)",
        ],
        hints=[
            "Начни с одной строки. Где будет нулевой знаменатель на каждом из трёх этапов?",
            "Нормируй строки с keepdims=True, затем используй стабильную сортировку отрицательных скоров.",
            "Для scores формы [B,N] выражение np.take_along_axis(labels, order[:, :3], axis=1) выберет разметку первых трёх кандидатов.",
        ],
        solution="""def solve(queries, docs, relevant, k):
    def normalize(x):
        norm = np.linalg.norm(x, axis=1, keepdims=True)
        return x / np.where(norm == 0, 1, norm)

    scores = normalize(queries) @ normalize(docs).T
    top = np.argsort(-scores, axis=1, kind="stable")[:, :k]
    found = np.take_along_axis(relevant, top, axis=1).sum(axis=1)
    total = relevant.sum(axis=1)
    valid = total > 0
    if not valid.any():
        return np.array([0., 0., len(queries)])
    return np.array([(found[valid] / total[valid]).mean(),
                     (found[valid] > 0).mean(), (~valid).sum()])""",
    ),
    dict(
        id="case-judge",
        skill="nlp.eval",
        title="Две версии ассистента",
        minutes=30,
        level=3,
        setup="import pandas as pd",
        signature="solve(log)",
        prompt=(
            "Команда сравнивает модели A и B. В log каждая строка — оценка ответа на запрос q в теме topic. "
            "Запрос относится ровно к одной теме. В score возможны пропуски и несколько оценок одной модели.\n"
            "1. Найди среднюю оценку каждой модели на каждом запросе без учёта пропусков.\n"
            "2. Оставь запросы, по которым у обеих моделей есть численная оценка. На запросе победа B даёт 1, ничья 0.5, проигрыш 0.\n"
            "3. Верни DataFrame с индексом topic по возрастанию, колонками pairs (число пар) и win_rate (средний балл победы B). "
            "Оставь все темы. При нуле пар поставь pairs=0 и win_rate=NaN.\n"
            "В примере в теме faq два парных запроса. Ничья и одна победа B дают win_rate=0.75. В chat пар нет."
        ),
        cases=[
            "(pd.DataFrame(dict(topic=['faq']*5+['chat'], q=[1,1,1,2,2,3], model=list('AABABA'), score=[3,5,4,1,4,5])),)",
            "(pd.DataFrame(dict(topic=['b','b','a','a','a','x'],q=[1,1,2,2,2,4],model=list('BAABBA'),score=[1,5,3,4,None,None])),)",
            "(pd.DataFrame(dict(topic=['x','y'], q=[1,2], model=['A','A'], score=[1,3])),)",
            "(pd.DataFrame(dict(topic=['z']*4,q=[2,1,1,2],model=list('BABA'),score=[0.,1.,0.,0.])),)",
        ],
        hints=[
            "Проверь, какой вес получает запрос, который оценило больше людей. Каждый парный запрос должен вносить один голос.",
            "Сначала агрегируй по теме, запросу и модели. Разверни модели в колонки, затем отфильтруй неполные пары.",
            "Пример для сохранения отсутствующей группы — counts.reindex(all_groups, fill_value=0). Среднее для такой группы лучше оставить NaN.",
        ],
        solution="""def solve(log):
    topics = sorted(log['topic'].unique())
    table = log.groupby(['topic', 'q', 'model']).score.mean().unstack()
    pairs = table.reindex(columns=['A', 'B']).dropna()
    points = (pairs.B > pairs.A).astype(float) + 0.5 * (pairs.B == pairs.A)
    result = points.groupby(level='topic').agg(pairs='size', win_rate='mean').reindex(topics)
    result['pairs'] = result['pairs'].fillna(0).astype(int)
    return result""",
    ),
    dict(
        id="case-pooling",
        skill="nlp.pool",
        title="Эмбеддинги для поиска дублей",
        minutes=30,
        level=3,
        setup="import torch",
        signature="solve(tokens, valid)",
        prompt=(
            "В одном батче лежат фрагменты базы знаний. tokens — вещественный тензор [B,T,D], valid — булев [B,T]. "
            "B не меньше 2. Паддинг может содержать большие числа.\n"
            "1. Для каждого текста усредни только настоящие токены. Пустому тексту сопоставь нулевой вектор.\n"
            "2. Вычисли матрицу косинусного сходства текстов. Для нулевого вектора сходство со всеми равно 0.\n"
            "3. Исключи сравнение текста с самим собой. Верни torch.long формы [B] с индексом самого похожего другого текста. "
            "При равенстве выбери меньший индекс. В примере два одинаково направленных текста и один пустой, ответ [1,0,0]."
        ),
        cases=[
            "(torch.tensor([[[1.,0.],[0.,99.]],[[2.,0.],[2.,0.]],[[0.,1.],[0.,1.]]]),torch.tensor([[1,0],[1,1],[0,0]],dtype=torch.bool))",
            "(torch.tensor([[[1.,0.]], [[-1.,0.]]]),torch.ones(2,1,dtype=torch.bool))",
            "(torch.zeros(4,2,3),torch.zeros(4,2,dtype=torch.bool))",
            "(torch.tensor([[[0.,9.],[1.,0.]],[[3.,0.],[2.,2.]],[[0.,1.],[1.,1.]],[[0.,4.],[0.,5.]]]),torch.tensor([[0,1],[1,1],[1,1],[1,1]],dtype=torch.bool))",
        ],
        hints=[
            "Проверь пустой текст и батч из двух противоположных векторов. Нулевая диагональ может выиграть у отрицательного сходства.",
            "Расширь маску по последней оси. Ограничь знаменатель снизу, нормируй представления и исключи диагональ до выбора максимума.",
            "В задаче выбора класса можно исключить запрещённые варианты через logits.masked_fill(forbidden, -torch.inf).",
        ],
        solution="""def solve(tokens, valid):
    mask = valid.unsqueeze(-1)
    x = (tokens * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1)
    norm = x.norm(dim=1, keepdim=True)
    x = x / torch.where(norm == 0, 1, norm)
    scores = x @ x.T
    scores.fill_diagonal_(-torch.inf)
    return scores.argmax(dim=1)""",
    ),
]
