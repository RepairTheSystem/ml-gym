"""Дополнительный практикум по классическому ML на данных языковых моделей."""

TASKS = [
    dict(
        id="ml-request-time",
        skill="ml.split",
        title="Временной срез логов запросов",
        minutes=5,
        level=1,
        prompt=(
            "В logs есть request_id и ts — время запроса в целых секундах. Даны две границы "
            "valid_start < test_start. Запросы до valid_start отнеси к 'train', при "
            "valid_start ≤ ts < test_start — к 'valid', начиная с test_start — к 'test'. "
            "Верни DataFrame со столбцами request_id, split. Сохрани исходный индекс и порядок "
            "запросов, даже если они не упорядочены по времени. Для примера при границах "
            "10 и 20 получатся метки ['test', 'train', 'valid', 'valid']."
        ),
        setup="import pandas as pd",
        signature="solve(logs, valid_start, test_start)",
        cases=[
            "(pd.DataFrame({'request_id': [8, 6, 4, 2], 'ts': [20, 9, 10, 19]}, index=[7, 2, 8, 1]), 10, 20)",
            "(pd.DataFrame({'request_id': [1, 4, 3], 'ts': [55, 55, 56]}, index=[9, 9, 3]), 55, 56)",
            "(pd.DataFrame({'request_id': [2, 3], 'ts': [90, 10]}, index=['q', 'r']), 100, 120)",
            "(pd.DataFrame({'request_id': [4], 'ts': [104]}), 1, 3)",
        ],
        solution=(
            "def solve(logs, valid_start, test_start):\n"
            "    result = logs[['request_id']].copy()\n"
            "    result['split'] = 'train'\n"
            "    result.loc[logs['ts'] >= valid_start, 'split'] = 'valid'\n"
            "    result.loc[logs['ts'] >= test_start, 'split'] = 'test'\n"
            "    return result"
        ),
        hints=[
            "Время каждой записи само определяет метку. Проверь отдельно оба граничных момента.",
            "Сначала заполни split общей меткой. Дальше уточни её с помощью loc и булевых масок.",
            "Для цен товаров можно задать t['size'] = 'S', затем t.loc[t['price'] >= 10, 'size'] = 'M' и аналогично повысить размер для цен от 20.",
        ],
    ),
    dict(
        id="ml-dialog-groups",
        skill="ml.split",
        title="Разбиение без утечки реплик",
        minutes=7,
        level=2,
        prompt=(
            "В messages каждая строка — реплика с message_id и dialog_id. Чтобы части одного "
            "диалога не попали в разные выборки, задай порядок диалогов по первому появлению "
            "в таблице. Предпоследний новый диалог целиком отнеси к 'valid', последний — к 'test', "
            "все более ранние — к 'train'. Есть как минимум три диалога, пропусков нет. Верни "
            "DataFrame со столбцами message_id, split и исходным индексом в порядке реплик. "
            "Для диалогов [8, 4, 8, 2, 4] метки равны ['train', 'valid', 'train', 'test', 'valid']."
        ),
        setup="import pandas as pd",
        signature="solve(messages)",
        cases=[
            "(pd.DataFrame({'message_id': [11, 12, 13, 14, 15], 'dialog_id': [8, 4, 8, 2, 4]}, index=[9, 4, 2, 5, 1]),)",
            "(pd.DataFrame({'message_id': [9, 2, 7, 6, 5, 8], 'dialog_id': ['z', 'z', 'b', 'x', 'a', 'z']}),)",
            "(pd.DataFrame({'message_id': [1, 2, 3], 'dialog_id': [3, 2, 1]}, index=[8, 7, 6]),)",
            "(pd.DataFrame({'message_id': [2, 7, 6, 4, 3, 1, 5], 'dialog_id': [9, 4, 1, 8, 7, 8, 7]}),)",
        ],
        solution=(
            "def solve(messages):\n"
            "    ids = messages['dialog_id'].unique()\n"
            "    held_out = {ids[-2]: 'valid', ids[-1]: 'test'}\n"
            "    split = messages['dialog_id'].map(held_out).fillna('train')\n"
            "    return messages[['message_id']].assign(split=split)"
        ),
        hints=[
            "В конце таблицы может ещё раз встретиться первый диалог. Его метка остаётся прежней.",
            "Series.unique сохраняет порядок первых появлений. Для переноса меток на все строки используй map и fillna.",
            "Для истории заказов first = orders['client'].unique()[0] находит первого клиента. Метки для всех его заказов даст orders['client'].map({first: 'first'}).fillna('other').",
        ],
    ),
    dict(
        id="ml-train-scaling",
        skill="ml.pipeline",
        title="Стандартизация признаков запроса",
        minutes=6,
        level=2,
        prompt=(
            "Строки train и valid содержат числовые признаки запросов к LLM. У обеих "
            "матриц одинаковое число столбцов D. Для каждого признака вычисли среднее и "
            "стандартное отклонение по train с делением дисперсии на число строк N. "
            "Вычти это среднее из значений valid и раздели на это отклонение. Если отклонение "
            "нулевое, дели на 1. Верни числовой массив той же формы, что valid, без округления. "
            "Train непуст, пропусков нет. Для train = [[2, 10], [6, 10]] и valid = "
            "[[8, 12], [4, 10]] получится [[2, 2], [0, 0]]."
        ),
        setup="import numpy as np",
        signature="solve(train, valid)",
        cases=[
            "(np.array([[2, 10], [6, 10]]), np.array([[8, 12], [4, 10]]))",
            "(np.array([[10.], [20.], [30.]]), np.array([[-10000.], [20.], [10000.]]))",
            "(np.array([[7., 0., -5.]]), np.array([[0., 2., -5.]]))",
            "(np.array([[1., 1.], [3., -1.]]), np.empty((0, 2)))",
        ],
        solution=(
            "def solve(train, valid):\n"
            "    mean = train.mean(axis=0)\n"
            "    scale = train.std(axis=0, ddof=0)\n"
            "    return (valid - mean) / np.where(scale == 0, 1, scale)"
        ),
        hints=[
            "Добавление ещё одного запроса в valid не должно изменить уже рассчитанные строки. Для постоянного признака всё равно вычти среднее.",
            "Примени mean и std с axis=0 только к train. Заменить нулевые знаменатели поможет np.where.",
            "Если каждая колонка — магазин, максимум продаж по прошлой неделе равен m = past.max(axis=0). Тогда today / np.where(m == 0, 1, m) сохраняет колонки.",
        ],
    ),
    dict(
        id="ml-language-vocabulary",
        skill="ml.pipeline",
        title="Кодирование языка запроса",
        minutes=7,
        level=2,
        prompt=(
            "Столбец lang в train и valid содержит непустые коды языков без пропусков. "
            "Обучи one-hot кодирование на train. Верни DataFrame для valid с одной колонкой "
            "на каждый встреченный в train язык. Названия колонок — коды языков в алфавитном "
            "порядке. Поставь 1 в колонке языка строки, остальные значения — 0. Неизвестный язык "
            "даёт строку нулей. Сохрани порядок и индекс valid. Для примера колонки ['en', 'ru'] "
            "и строки [[0, 1], [0, 0], [1, 0]]."
        ),
        setup="import pandas as pd",
        signature="solve(train, valid)",
        cases=[
            "(pd.DataFrame({'lang': ['ru', 'en', 'ru']}), pd.DataFrame({'lang': ['ru', 'de', 'en']}, index=[8, 2, 3]))",
            "(pd.DataFrame({'lang': ['tr', 'fr', 'zh']}), pd.DataFrame({'lang': ['fr', 'fr']}, index=[2, 2]))",
            "(pd.DataFrame({'lang': ['ja']}), pd.DataFrame({'lang': ['en', 'sv']}, index=['b', 'a']))",
            "(pd.DataFrame({'lang': ['it', 'en']}), pd.DataFrame({'lang': pd.Series([], dtype='str')}))",
        ],
        solution=(
            "def solve(train, valid):\n"
            "    languages = sorted(train['lang'].unique())\n"
            "    encoded = pd.get_dummies(valid['lang'], dtype=int)\n"
            "    return encoded.reindex(columns=languages, fill_value=0)"
        ),
        hints=[
            "Список столбцов должен оставаться неизменным даже при появлении новых языков в valid.",
            "Получи отсортированные значения train через unique. К результату pd.get_dummies для valid примени reindex с нужными колонками и fill_value=0.",
            "Для размеров футболок: pd.get_dummies(items['size'], dtype=int).reindex(columns=['S', 'M', 'L'], fill_value=0). Размер XL даст три нуля.",
        ],
    ),
    dict(
        id="ml-judge-prf",
        skill="ml.metrics",
        title="Качество детектора ошибок в ответах",
        minutes=6,
        level=1,
        prompt=(
            "В бинарных векторах одинаковой длины y_true и y_pred единица означает, что в "
            "ответе LLM есть ошибка. Первый вектор — разметка эксперта, второй — предсказания "
            "детектора. Верни числовой массив [precision, recall, F1] для класса 1 без "
            "округления. Каждая метрика с нулевым знаменателем равна 0. Для примера из трёх "
            "отмеченных ответов два действительно ошибочны, ещё две ошибки пропущены. "
            "Ожидается [2/3, 1/2, 4/7]."
        ),
        setup="import numpy as np",
        signature="solve(y_true, y_pred)",
        cases=[
            "(np.array([1, 0, 1, 1, 1, 0]), np.array([1, 1, 1, 0, 0, 0]))",
            "(np.array([0, 0]), np.array([0, 0]))",
            "(np.array([0, 0, 0]), np.array([0, 1, 0]))",
            "(np.array([1, 1]), np.array([0, 0]))",
            "(np.array([True, False, True]), np.array([True, False, True]))",
        ],
        solution=(
            "def solve(y_true, y_pred):\n"
            "    actual = (y_true == 1).sum()\n"
            "    predicted = (y_pred == 1).sum()\n"
            "    tp = ((y_true == 1) & (y_pred == 1)).sum()\n"
            "    precision = tp / predicted if predicted else 0.0\n"
            "    recall = tp / actual if actual else 0.0\n"
            "    f1 = 2 * tp / (actual + predicted) if actual + predicted else 0.0\n"
            "    return np.array([precision, recall, f1])"
        ),
        hints=[
            "Определи три количества — сколько ошибок нашёл детектор, сколько их было по разметке и сколько ответов пометил детектор.",
            "TP — сумма пересечения двух булевых масок. Precision делит TP на число предсказанных единиц, recall — на число реальных. F1 — их гармоническое среднее.",
            "Если поиск вернул 5 документов, релевантных всего 4, а в выдаче их 3, то precision = 3/5, recall = 3/4, F1 = 2 × 3 / (5 + 4).",
        ],
    ),
    dict(
        id="ml-escalation-threshold",
        skill="ml.metrics",
        title="Порог передачи запросов оператору",
        minutes=10,
        level=3,
        prompt=(
            "Метка 1 означает, что запрос требует оператора. При score ≥ порога модель "
            "передаёт запрос оператору. Среди порогов из thresholds выбери на valid тот, "
            "который даёт наибольший precision при recall ≥ 0.8. При равенстве precision "
            "выбери больший порог. Затем примени его к test. Верни числовой массив "
            "[порог, precision на test, recall на test] без округления. При нулевом знаменателе "
            "метрика равна 0. Метки бинарные, оценки от 0 до 1, в valid есть единицы, "
            "в thresholds есть 0. В примере подходит порог 0.4, на test ответ [0.4, 0.5, 1.0]."
        ),
        setup="import numpy as np",
        signature="solve(valid_y, valid_score, test_y, test_score, thresholds)",
        cases=[
            "(np.array([1, 0, 1, 0]), np.array([0.9, 0.1, 0.4, 0.3]), np.array([1, 0, 0]), np.array([0.8, 0.4, 0.2]), np.array([0.0, 0.4, 0.9]))",
            "(np.array([1, 1, 1, 1, 1, 0]), np.array([0.9, 0.9, 0.8, 0.7, 0.5, 0.4]), np.array([1, 1, 0]), np.array([0.6, 0.7, 0.1]), np.array([0.7, 0.5, 0.0, 0.8]))",
            "(np.array([0, 1, 0]), np.array([0.9, 0.2, 0.1]), np.array([0, 1]), np.array([0.0, 1.0]), np.array([1.0, 0.5, 0.0]))",
            "(np.array([1, 0]), np.array([0.8, 0.3]), np.array([1, 0]), np.array([0.7, 0.6]), np.array([0.8, 0.1, 0.0]))",
            "(np.array([1, 0]), np.array([0.8, 0.3]), np.array([0, 0]), np.array([1.0, 0.6]), np.array([0.8, 0.1, 0.0]))",
            "(np.array([1, 1, 1, 1, 1, 0]), np.array([0.95, 0.88, 0.79, 0.78, 0.55, 0.77]), np.array([0, 1, 1]), np.array([0.5, 0.65, 0.3]), np.array([0.7, 0.5, 0.0]))",
        ],
        solution=(
            "def solve(valid_y, valid_score, test_y, test_score, thresholds):\n"
            "    def metrics(y, scores, threshold):\n"
            "        passed = scores >= threshold\n"
            "        tp = (passed & (y == 1)).sum()\n"
            "        return tp / max(1, passed.sum()), tp / max(1, y.sum())\n"
            "    options = []\n"
            "    for t in thresholds:\n"
            "        precision, recall = metrics(valid_y, valid_score, t)\n"
            "        if recall >= 0.8:\n"
            "            options.append((precision, t))\n"
            "    threshold = max(options)[1]\n"
            "    return np.array([threshold, *metrics(test_y, test_score, threshold)])"
        ),
        hints=[
            "Сначала выбери порог, имея перед собой только valid и список кандидатов. Проверь случаи точного совпадения score с порогом и recall с нижней границей.",
            "Удобно вынести подсчёт двух метрик в отдельную функцию. Для допустимых вариантов сравни пары (precision, порог) через max.",
            "Если у двух моделей одинаковая точность, можно предпочесть более быструю. Например, max([(0.9, 10), (0.9, 20), (0.8, 30)]) вернёт (0.9, 20) при скорости в запросах в секунду.",
        ],
    ),
]
