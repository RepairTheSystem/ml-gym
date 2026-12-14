"""Задачи на отбор строк, агрегирование, групповые признаки и объединение таблиц."""

TASKS = [
    dict(
        id="pd-paid-cities",
        skill="pd.select",
        title="Оплаченные заказы двух городов",
        minutes=4,
        level=1,
        prompt=(
            "В df каждая строка — заказ. Оставь заказы со status равным 'paid' из городов "
            "'Moscow' и 'Kazan'. Строки без города пропусти. Верни DataFrame со столбцами "
            "order_id и amount в таком порядке. Сохрани исходные индексы и порядок строк, "
            "даже если подходящих заказов нет. В примере останутся заказы 31 и 34 "
            "с индексами 8 и 1."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'order_id': [31, 32, 33, 34], 'city': ['Kazan', 'Moscow', 'Tula', 'Moscow'], 'status': ['paid', 'new', 'paid', 'paid'], 'amount': [120, 80, 200, 50]}, index=[8, 3, 5, 1]),)",
            "(pd.DataFrame({'city': [None, 'Kazan', 'Kazan'], 'amount': [50, 0, 7], 'status': ['paid', 'paid', 'paid'], 'order_id': [10, 6, 8]}, index=[4, 9, 2]),)",
            "(pd.DataFrame({'city': ['Tula', 'Moscow'], 'status': ['paid', 'cancelled'], 'order_id': [4, 7], 'amount': [80, 90]}, index=[6, 9]),)",
        ],
        solution=(
            "def solve(df):\n"
            "    mask = (df['status'] == 'paid') & df['city'].isin(['Moscow', 'Kazan'])\n"
            "    return df.loc[mask, ['order_id', 'amount']]"
        ),
        hints=[
            "Проверь для каждой строки два независимых условия. Оба должны быть истинны.",
            "Для списка городов подойдёт isin. Соедини маски через & и выбери столбцы через loc.",
            "В логе игр: ok = (games['points'] > 0) & games['team'].isin(['A', 'B']). Затем games.loc[ok, ['team', 'points']].",
        ],
    ),
    dict(
        id="pd-review-queue",
        skill="pd.select",
        title="Ответы LLM для ручной проверки",
        minutes=5,
        level=2,
        prompt=(
            "В логе ответов LLM risk — оценка риска ошибки. Выбери ответы, которые ещё "
            "не проверил эксперт (reviewed равен False) и у которых risk не ниже 0.7. "
            "Строки без оценки пропусти. Верни DataFrame с колонками answer_id, risk "
            "в исходном порядке строк и с исходным индексом. В примере подходят ответы 7 и 5."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'answer_id': [7, 8, 5, 3], 'reviewed': [False, True, False, False], 'risk': [0.7, 0.99, 0.9, 0.65]}, index=[16, 22, 4, 9]),)",
            "(pd.DataFrame({'risk': [None, 0.6999, 1.0], 'reviewed': [False, False, True], 'answer_id': [11, 20, 4]}),)",
            "(pd.DataFrame({'answer_id': [42, 3, 12], 'reviewed': [True, False, False], 'risk': [0.7, 0.8, 0.7]}, index=['c', 'a', 'b']),)",
        ],
        solution=(
            "def solve(df):\n"
            "    mask = ~df['reviewed'] & (df['risk'] >= 0.7)\n"
            "    return df.loc[mask, ['answer_id', 'risk']]"
        ),
        hints=[
            "Проверь отдельно риск ровно 0.7 и высокий риск у уже проверенного ответа.",
            "Инвертируй булеву Series через ~. Сравнение перед объединением через & возьми в скобки.",
            "Для открытых заявок с высоким приоритетом: jobs.loc[~jobs['closed'] & (jobs['priority'] >= 3), ['id', 'priority']].",
        ],
    ),
    dict(
        id="pd-stock-labels",
        skill="pd.select",
        title="Остатки по списку артикулов",
        minutes=6,
        level=3,
        prompt=(
            "Каталог df отсортирован по цене. В индексе уникальные артикулы, столбцы price "
            "и stock содержат цену и остаток. Для заявки на артикулы 20, 10, 40 верни Series "
            "с ценами в порядке заявки. Индекс результата — артикулы. Пропусти отсутствующие "
            "артикулы и позиции с остатком ≤ 0. В примере ответ — 20 → 90, 10 → 30."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'price': [20, 30, 55, 90], 'stock': [8, 4, 0, 1]}, index=[30, 10, 40, 20]),)",
            "(pd.DataFrame({'price': [12, 33, 41], 'stock': [3, 0, 2]}, index=[40, 50, 10]),)",
            "(pd.DataFrame({'price': [7, 8, 9], 'stock': [0, -1, 1]}, index=[10, 20, 90]),)",
        ],
        solution=(
            "def solve(df):\n"
            "    requested = df.reindex([20, 10, 40])\n"
            "    return requested.loc[requested['stock'] > 0, 'price']"
        ),
        hints=[
            "Здесь важен порядок заявки. Артикул обозначает метку строки, он не связан с её позицией.",
            "Сначала задай нужный порядок через reindex. У отсутствующей позиции появится пропуск, который отсеется при проверке остатка.",
            "Если индекс — ID учеников, rows = grades.reindex([5, 2, 8]) расположит их по списку. Далее rows.loc[rows['score'] >= 60, 'name'] вернёт имена сдавших.",
        ],
    ),
    dict(
        id="pd-judge-disagreement",
        skill="pd.select",
        title="Расхождения между экспертом и LLM",
        minutes=5,
        level=2,
        prompt=(
            "В df для каждого ответа записаны answer_id, оценка эксперта human и оценка "
            "LLM-судьи judge. Обе шкалы бинарные, возможны пропуски. Верни Series из "
            "answer_id тех строк, где обе оценки известны и расходятся. Сохрани порядок "
            "и индекс. В примере нужны ответы 14 и 11 с индексами 9 и 2."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'answer_id': [14, 18, 11, 7], 'human': [1, None, 0, 1], 'judge': [0, 1, 1, 1]}, index=[9, 4, 2, 6]),)",
            "(pd.DataFrame({'answer_id': [2, 3, 4], 'human': [0, None, 1], 'judge': [None, None, 1]}),)",
            "(pd.DataFrame({'answer_id': [71, 53, 17], 'human': [0, 1, 0], 'judge': [0, 0, 1]}, index=['q', 'x', 'a']),)",
        ],
        solution=(
            "def solve(df):\n"
            "    known = df['human'].notna() & df['judge'].notna()\n"
            "    return df.loc[known & (df['human'] != df['judge']), 'answer_id']"
        ),
        hints=[
            "Оценка 0 считается известной. Отдельно проверь строки, где отсутствует только одна из оценок.",
            "Используй notna у каждого столбца и соедини две проверки с условием неравенства через &.",
            "Для обновления адресов: ok = users['new'].notna() & users['old'].notna(). Затем users.loc[ok & (users['new'] != users['old']), 'id'].",
        ],
    ),
    dict(
        id="pd-empty-responses",
        skill="pd.select",
        title="Пустые ответы при успешном запросе",
        minutes=6,
        level=3,
        prompt=(
            "Проверь логи генерации. Нужны запросы со status равным 200, у которых текст "
            "reply отсутствует, пуст или состоит только из пробельных символов. Строка "
            "'0' считается содержательным ответом. Верни DataFrame с колонками request_id, "
            "model в исходном порядке, сохранив индекс. В примере останутся запросы 5 и 2."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'request_id': [5, 3, 2, 9], 'model': ['a', 'b', 'b', 'a'], 'status': [200, 500, 200, 200], 'reply': ['   ', '', None, 'ok']}, index=[3, 7, 1, 4]),)",
            "(pd.DataFrame({'request_id': [4, 8, 1, 6], 'model': ['b', 'b', 'a', 'c'], 'status': [200, 200, 200, 201], 'reply': ['0', '', ' \\t\\n', None]}),)",
            "(pd.DataFrame({'request_id': [1, 2], 'model': ['a', 'a'], 'status': [200, 503], 'reply': [' yes ', None]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    empty = df['reply'].fillna('').str.strip().eq('')\n"
            "    return df.loc[(df['status'] == 200) & empty, ['request_id', 'model']]"
        ),
        hints=[
            "Можно привести все виды отсутствующего текста к одной пустой строке. При этом проверь и статус.",
            "Сначала замени пропуски через fillna, затем убери пробельные символы с краёв с помощью str.strip.",
            "Пустые имена учеников можно найти так: users['name'].fillna('').str.strip().eq('').",
        ],
    ),
    dict(
        id="pd-category-revenue",
        skill="pd.groupby",
        title="Выручка и покупатели категорий",
        minutes=6,
        level=1,
        prompt=(
            "Каждая строка df — оплаченный заказ. Верни DataFrame с одной строкой на категорию. "
            "Индекс category отсортируй по возрастанию. Столбцы по порядку — revenue "
            "(сумма amount) и buyers (число разных user_id). Повторная покупка увеличивает "
            "выручку, покупатель учитывается один раз в каждой категории. В примере для "
            "books получится [70, 2], для games — [45, 1]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'category': ['games', 'books', 'books', 'games'], 'user_id': [7, 7, 5, 7], 'amount': [30, 50, 20, 15]}),)",
            "(pd.DataFrame({'category': ['b', 'a', 'c', 'b', 'b'], 'user_id': [2, 3, 3, 1, 2], 'amount': [3, 8, 8, 3, 3]}, index=[7, 9, 6, 4, 1]),)",
            "(pd.DataFrame({'category': ['food', 'food'], 'user_id': [1, 1], 'amount': [10, 10]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    return df.groupby('category', sort=True).agg(\n"
            "        revenue=('amount', 'sum'), buyers=('user_id', 'nunique')\n"
            "    )"
        ),
        hints=[
            "Для выручки важен каждый заказ, для числа покупателей важны разные ID внутри категории.",
            "Объедини groupby и именованные агрегации agg. Для числа разных значений подойдёт nunique.",
            "Для парка такси: rides.groupby('city').agg(km=('distance', 'sum'), cars=('car_id', 'nunique')).",
        ],
    ),
    dict(
        id="pd-author-audience",
        skill="pd.groupby",
        title="Аудитория авторов",
        minutes=7,
        level=2,
        prompt=(
            "Каждая строка — посещение статьи. Учитывай только посещения дольше 0 секунд. "
            "Для каждого автора верни число разных читателей и суммарное время чтения. "
            "В результате нужен DataFrame со столбцами author, readers, seconds и обычным "
            "индексом от 0. Упорядочи по имени автора по возрастанию. Авторов без подходящих "
            "визитов пропусти. В примере получатся ['Ann', 1, 30] и ['Max', 2, 55]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'author': ['Max', 'Ann', 'Max', 'Ann', 'Ann'], 'reader_id': [1, 7, 3, 7, 2], 'seconds': [15, 20, 40, 10, 0]}),)",
            "(pd.DataFrame({'author': ['Yu', 'Li', 'Bo', 'Li'], 'reader_id': [4, 2, 2, 1], 'seconds': [0, 5, 5, 8]}, index=[5, 7, 1, 9]),)",
            "(pd.DataFrame({'author': ['Uma', 'Eva'], 'reader_id': [1, 6], 'seconds': [0, 0]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    visits = df.loc[df['seconds'] > 0]\n"
            "    return visits.groupby('author', as_index=False, sort=True).agg(\n"
            "        readers=('reader_id', 'nunique'), seconds=('seconds', 'sum')\n"
            "    )"
        ),
        hints=[
            "Отсей визиты нулевой длины до подсчёта читателей. Один читатель может заходить несколько раз.",
            "У groupby есть параметр as_index=False. В agg задай отдельное имя каждой статистики.",
            "Для отчёта по рейсам: flights.groupby('airport', as_index=False).agg(planes=('tail', 'nunique'), hours=('hours', 'sum')).",
        ],
    ),
    dict(
        id="pd-model-pass-rate",
        skill="pd.groupby",
        title="Доля принятых ответов по моделям",
        minutes=8,
        level=3,
        prompt=(
            "Каждая строка — ответ модели model. Столбец accepted равен 1, если эксперт "
            "принял ответ, и 0 иначе. Для моделей с двумя ответами или более верни "
            "DataFrame со столбцами answers (число ответов) и rate (доля принятых ответов "
            "от 0 до 1, без округления). Индекс model упорядочи по убыванию rate, при "
            "равенстве — по возрастанию названия. В примере модель b даёт [2, 1.0], "
            "затем модель a даёт [2, 0.5]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'model': ['a', 'b', 'c', 'a', 'b'], 'accepted': [1, 1, 1, 0, 1]}),)",
            "(pd.DataFrame({'model': ['d', 'b', 'd', 'b', 'a', 'a', 'a'], 'accepted': [0, 1, 1, 0, 0, 0, 1]}),)",
            "(pd.DataFrame({'model': ['f', 'c', 'e', 'f', 'c'], 'accepted': [0, 0, 1, 0, 0]}, index=[9, 8, 7, 4, 3]),)",
            "(pd.DataFrame({'model': ['b', 'a'], 'accepted': [1, 0]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    stats = df.groupby('model').agg(\n"
            "        answers=('accepted', 'size'), rate=('accepted', 'mean')\n"
            "    )\n"
            "    return stats.loc[stats['answers'] >= 2].sort_values(\n"
            "        ['rate', 'model'], ascending=[False, True]\n"
            "    )"
        ),
        hints=[
            "Каждый ответ входит в знаменатель, включая отклонённые. Ограничение на число ответов проверяется после подсчёта.",
            "Среднее бинарного столбца — доля единиц. В agg пригодятся size и mean. В sort_values можно указать имя уровня индекса.",
            "Рейтинг команд: t = games.groupby('team').agg(n=('won', 'size'), rate=('won', 'mean')). Затем t.sort_values(['rate', 'team'], ascending=[False, True]).",
        ],
    ),
    dict(
        id="pd-topic-language",
        skill="pd.groupby",
        title="Покрытие разметкой по теме и языку",
        minutes=7,
        level=2,
        prompt=(
            "В df каждый ответ относится к теме topic и языку lang. Непустое значение "
            "label (0 или 1) означает, что эксперт завершил разметку. Для каждой встреченной "
            "пары верни число размеченных ответов. Включи пары с нулём оценок. Нужен DataFrame "
            "с колонками topic, lang, labeled и индексом от 0, отсортированный по topic, "
            "затем по lang по возрастанию. В примере получится chat/en → 1, chat/ru → 0, code/ru → 2."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'topic': ['code', 'chat', 'code', 'chat'], 'lang': ['ru', 'ru', 'ru', 'en'], 'label': [1, None, 0, 0]}),)",
            "(pd.DataFrame({'topic': ['qa', 'qa', 'qa'], 'lang': ['de', 'en', 'de'], 'label': [None, None, None]}),)",
            "(pd.DataFrame({'topic': ['t', 'b', 'b', 'b'], 'lang': ['fr', 'fr', 'fr', 'en'], 'label': [0, None, 0, 1]}, index=[9, 4, 2, 7]),)",
        ],
        solution=(
            "def solve(df):\n"
            "    return df.groupby(['topic', 'lang'], as_index=False, sort=True).agg(\n"
            "        labeled=('label', 'count')\n"
            "    )"
        ),
        hints=[
            "Если удалить строки с пропусками до подсчёта, можно потерять целиком неразмеченную пару.",
            "Сгруппируй по списку из двух столбцов. count учитывает нули и пропускает отсутствующие оценки.",
            "Число сданных экзаменов по предметам и семестрам: exams.groupby(['course', 'term'], as_index=False).agg(taken=('score', 'count')).",
        ],
    ),
    dict(
        id="pd-ttft-p95",
        skill="pd.groupby",
        title="Время до первого токена",
        minutes=8,
        level=3,
        prompt=(
            "В логе запросов к LLM есть model и ttft_ms — время до первого токена "
            "в миллисекундах. Для каждой модели вычисли 95-й перцентиль среди известных "
            "неотрицательных значений с линейной интерполяцией. Модели без таких наблюдений "
            "пропусти. Верни Series с названиями моделей в индексе по алфавиту, без округления. "
            "В примере a → 290.0, b → 48.0."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'model': ['b', 'a', 'a', 'b', 'x'], 'ttft_ms': [10, 300, 100, 50, -1]}),)",
            "(pd.DataFrame({'model': ['d', 'c', 'd', 'b', 'd'], 'ttft_ms': [0, None, 20, 31, 100]}),)",
            "(pd.DataFrame({'model': ['small', 'large'], 'ttft_ms': [-1, None]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    valid = df.loc[df['ttft_ms'] >= 0]\n"
            "    return valid.groupby('model', sort=True)['ttft_ms'].quantile(0.95)"
        ),
        hints=[
            "Время 0 допустимо. Отрицательные значения и пропуски убери до вычисления перцентиля.",
            "У сгруппированного столбца есть quantile. Вероятность задаётся от 0 до 1, по умолчанию интерполяция линейная.",
            "Верхний квартиль времени доставки по городам: orders.groupby('city')['minutes'].quantile(0.75).",
        ],
    ),
    dict(
        id="pd-category-score",
        skill="pd.transform",
        title="Средний скор по категории ответа",
        minutes=6,
        level=1,
        prompt=(
            "В логе ответов LLM df есть столбцы category и score. Верни DataFrame со всеми "
            "исходными столбцами и добавь в конец category_mean — средний score по категории "
            "каждого ответа. Сохрани индекс, порядок и число строк. Значения не округляй. "
            "Для пяти ответов в примере новый столбец равен [0.5, 0.6, 0.5, 0.6, 0.5]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'category': ['chat', 'code', 'chat', 'code', 'chat'], 'score': [0.2, 0.8, 0.5, 0.4, 0.8]}, index=[7, 1, 6, 2, 4]),)",
            "(pd.DataFrame({'category': ['c', 'a', 'b', 'a'], 'score': [0.0, 0.5, 0.8, 1.0], 'answer_id': [10, 20, 30, 40]}, index=['z', 'x', 'a', 't']),)",
            "(pd.DataFrame({'category': ['a', 'a', 'a'], 'score': [0.1, 0.1, 0.9]}, index=[9, 4, 9]),)",
        ],
        solution=(
            "def solve(df):\n"
            "    means = df.groupby('category')['score'].transform('mean')\n"
            "    return df.assign(category_mean=means)"
        ),
        hints=[
            "Подумай, сколько средних значений нужно записать в новую колонку, если строк пять, а категорий две.",
            "Метод transform у сгруппированного столбца возвращает результат длины исходной таблицы. Укажи операцию mean.",
            "Для каждой поездки можно вернуть максимум по городу: trips.groupby('city')['fare'].transform('max').",
        ],
    ),
    dict(
        id="pd-order-share",
        skill="pd.transform",
        title="Доля заказа в покупках клиента",
        minutes=7,
        level=2,
        prompt=(
            "Каждая строка df — один заказ пользователя user_id. Все суммы amount положительные. "
            "Верни Series с долей каждого заказа в общей сумме покупок того же клиента. "
            "Сохрани исходный индекс и порядок строк. Доли от 0 до 1 не округляй. "
            "В примере ответ [0.25, 1.0, 0.75]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'user_id': [4, 2, 4], 'amount': [10, 45, 30]}, index=[8, 5, 1]),)",
            "(pd.DataFrame({'user_id': [3, 7, 7, 3, 7], 'amount': [2, 1, 1, 1, 1]}, index=[9, 0, 6, 1, 3]),)",
            "(pd.DataFrame({'user_id': [8, 1, 2], 'amount': [0.5, 1.5, 0.5]}, index=['a', 'b', 'a']),)",
        ],
        solution=(
            "def solve(df):\n"
            "    totals = df.groupby('user_id')['amount'].transform('sum')\n"
            "    return df['amount'] / totals"
        ),
        hints=[
            "В знаменателе каждой строки нужна сумма именно её клиента. Для клиента с одним заказом доля равна единице.",
            "Примени transform('sum') к сгруппированному столбцу. Так знаменатели будут иметь тот же индекс, что и числители.",
            "Доли игроков в очках команды: players['points'] / players.groupby('team')['points'].transform('sum').",
        ],
    ),
    dict(
        id="pd-price-delta",
        skill="pd.transform",
        title="Отклонение цены от медианы",
        minutes=7,
        level=3,
        prompt=(
            "Для каждой строки каталога вычисли цену price минус медиана цен той же категории "
            "category. Пропущенные цены исключи из расчёта медианы, на их местах в результате "
            "оставь NaN. Для группы из двух цен медиана равна их полусумме. Верни Series "
            "с исходным индексом и порядком, без округления. В примере ответ [-10, 0, 10, NaN]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'category': ['a', 'b', 'a', 'a'], 'price': [10, 7, 30, None]}, index=[8, 4, 5, 0]),)",
            "(pd.DataFrame({'category': ['b', 'a', 'b', 'b', 'a'], 'price': [1, 20, 100, 2, 21]}, index=[2, 8, 4, 9, 1]),)",
            "(pd.DataFrame({'category': ['x', 'y', 'x', 'z'], 'price': [None, 5.5, None, 0.0]}, index=['a', 'b', 'c', 'd']),)",
        ],
        solution=(
            "def solve(df):\n"
            "    medians = df.groupby('category')['price'].transform('median')\n"
            "    return df['price'] - medians"
        ),
        hints=[
            "Сопоставь каждой позиции медиану её категории. Товар дешевле медианы получит отрицательное значение.",
            "Используй transform('median') для цен по категории. Медиана пропускает NaN, а вычитание сохраняет их.",
            "Отклонение от средней температуры за месяц: days['temp'] - days.groupby('month')['temp'].transform('mean').",
        ],
    ),
    dict(
        id="pd-dialog-budget",
        skill="pd.transform",
        title="Накопленный расход токенов",
        minutes=6,
        level=2,
        prompt=(
            "Сообщения в df идут по времени, разные диалоги dialog_id перемешаны. Для каждой "
            "строки вычисли, сколько токенов уже потрачено в её диалоге с учётом текущего "
            "сообщения. В tokens указано число токенов только одного сообщения. Верни Series "
            "в исходном порядке с исходным индексом. В примере ответ [4, 3, 6, 6, 8]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'dialog_id': [2, 1, 2, 2, 1], 'tokens': [4, 3, 2, 0, 5]}, index=[7, 1, 8, 4, 5]),)",
            "(pd.DataFrame({'dialog_id': ['a', 'b', 'c'], 'tokens': [0, 8, 12]}, index=[5, 3, 5]),)",
            "(pd.DataFrame({'dialog_id': [7, 7, 7, 7], 'tokens': [2, 3, 8, 1]}, index=['d', 'a', 'q', 'x']),)",
        ],
        solution=("def solve(df):\n" "    return df.groupby('dialog_id')['tokens'].cumsum()"),
        hints=[
            "Для каждого диалога нужен собственный счётчик. Следующее сообщение не должно менять ответ для предыдущего.",
            "Примени cumsum к столбцу после группировки. Порядок сообщений уже задан.",
            "Сумма покупок каждого клиента с начала дня на момент заказа: orders.groupby('client')['price'].cumsum().",
        ],
    ),
    dict(
        id="pd-rag-rank",
        skill="pd.transform",
        title="Ранги документов в выдаче RAG",
        minutes=7,
        level=3,
        prompt=(
            "В df каждая строка — найденный документ. Внутри запроса query_id присвой ему "
            "ранг по убыванию similarity. Максимум получает 1, равные значения делят ранг, "
            "после равенства номера идут без пропусков. Верни Series с рангами в исходном "
            "порядке строк, сохранив индекс. Для примера ожидаются [2, 1, 1, 1, 3]."
        ),
        setup="import pandas as pd",
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'query_id': [4, 2, 4, 4, 4], 'similarity': [0.7, 0.6, 0.9, 0.9, 0.3]}, index=[6, 9, 4, 7, 2]),)",
            "(pd.DataFrame({'query_id': [1, 1, 2, 2, 1], 'similarity': [-0.5, 0.1, -0.5, -0.1, -0.5]}),)",
            "(pd.DataFrame({'query_id': ['x', 'x', 'y'], 'similarity': [0.2, 0.2, 0.2]}, index=['a', 'b', 'a']),)",
        ],
        solution=(
            "def solve(df):\n"
            "    return df.groupby('query_id')['similarity'].rank(method='dense', ascending=False)"
        ),
        hints=[
            "Ранг — единица плюс число разных оценок, которые выше текущей в рамках того же запроса.",
            "Для ранжирования внутри группы подойдёт rank. Вариант dense исключает пропуски после равных оценок.",
            "Места на олимпиаде по классам: results.groupby('grade')['score'].rank(method='dense', ascending=False).",
        ],
    ),
    dict(
        id="pd-answer-labels",
        skill="pd.merge",
        title="Сопоставить ответы LLM и разметку",
        minutes=5,
        level=1,
        prompt=(
            "В answers записаны answer_id и model, в labels — answer_id и оценка label "
            "(0 или 1). В каждой таблице ID уникальны. Добавь оценку к каждому ответу, "
            "оставляя NaN при отсутствии разметки. Лишние оценки исключи. Верни DataFrame "
            "с колонками answer_id, model, label в порядке answers и с индексом от 0. "
            "В примере колонка label равна [1, NaN, 0]."
        ),
        setup="import pandas as pd",
        signature="solve(answers, labels)",
        cases=[
            "(pd.DataFrame({'answer_id': [7, 4, 9], 'model': ['a', 'b', 'b']}), pd.DataFrame({'answer_id': [9, 7, 2], 'label': [0, 1, 1]}))",
            "(pd.DataFrame({'answer_id': [12, 3], 'model': ['b', 'a']}, index=[5, 2]), pd.DataFrame({'answer_id': [5], 'label': [1]}))",
            "(pd.DataFrame({'answer_id': [2, 1], 'model': ['c', 'c']}, index=[8, 4]), pd.DataFrame({'answer_id': [1, 2], 'label': [1, 0]}, index=[9, 1]))",
        ],
        solution=(
            "def solve(answers, labels):\n"
            "    return answers.merge(labels, on='answer_id', how='left')"
        ),
        hints=[
            "Определи, какая таблица задаёт число и порядок итоговых строк. Значение 0 — полноценная оценка.",
            "Метод merge с how='left' сохраняет каждую запись слева. В on укажи общий ключ.",
            "Товары с ценами, включая позиции без цены: items.merge(prices, on='sku', how='left').",
        ],
    ),
    dict(
        id="pd-token-cost",
        skill="pd.merge",
        title="Стоимость токенов по тарифам",
        minutes=7,
        level=2,
        prompt=(
            "В requests заданы request_id, модель model, число входных in_tokens и выходных "
            "out_tokens. В prices для каждой модели указаны тарифы in_rate и out_rate за "
            "тысячу токенов. В справочнике одна строка на модель, все нужные тарифы есть. "
            "Верни DataFrame с колонками request_id и cost (суммарная стоимость входа и "
            "выхода без округления), в порядке requests, с индексом от 0. В примере cost "
            "равен [1.5, 0.4, 0.8]."
        ),
        setup="import pandas as pd",
        signature="solve(requests, prices)",
        cases=[
            "(pd.DataFrame({'request_id': [8, 2, 1], 'model': ['b', 'a', 'b'], 'in_tokens': [500, 400, 0], 'out_tokens': [125, 0, 200]}), pd.DataFrame({'model': ['a', 'b'], 'in_rate': [1, 2], 'out_rate': [3, 4]}))",
            "(pd.DataFrame({'request_id': [6], 'model': ['mini'], 'in_tokens': [17], 'out_tokens': [1]}, index=[6]), pd.DataFrame({'model': ['mini', 'large'], 'in_rate': [0.1, 2], 'out_rate': [0.4, 10]}))",
            "(pd.DataFrame({'request_id': [7, 4], 'model': ['t', 't'], 'in_tokens': [2000, 0], 'out_tokens': [2500, 0]}, index=[9, 0]), pd.DataFrame({'model': ['t'], 'in_rate': [1.5], 'out_rate': [4]}))",
        ],
        solution=(
            "def solve(requests, prices):\n"
            "    df = requests.merge(prices, on='model', how='left')\n"
            "    df['cost'] = (df['in_tokens'] * df['in_rate'] + df['out_tokens'] * df['out_rate']) / 1000\n"
            "    return df[['request_id', 'cost']]"
        ),
        hints=[
            "Тариф выбирается по названию модели. Считай вход и выход по отдельности и проверь единицу тарификации.",
            "После merge по model у каждой строки будут оба тарифа. Используй поэлементное умножение столбцов.",
            "Пример расчёта стоимости ткани по цене за метр: t = orders.merge(rates, on='fabric', how='left'), затем t['cost'] = t['cm'] * t['per_meter'] / 100.",
        ],
    ),
    dict(
        id="pd-latest-review",
        skill="pd.merge",
        title="Последняя версия экспертной оценки",
        minutes=8,
        level=3,
        prompt=(
            "В answers по одной строке на answer_id. В reviews для одного ответа бывает "
            "несколько оценок score, их целые номера version различны в пределах ответа. "
            "Нужна оценка с наибольшей версией независимо от порядка строк. Верни DataFrame "
            "с колонками answer_id, score в порядке answers и с индексом от 0. Ответам без "
            "оценок поставь NaN, лишние оценки исключи. В примере score равен [2, 5, NaN]."
        ),
        setup="import pandas as pd",
        signature="solve(answers, reviews)",
        cases=[
            "(pd.DataFrame({'answer_id': [8, 3, 4]}), pd.DataFrame({'answer_id': [3, 8, 3, 8], 'version': [1, 3, 2, 1], 'score': [1, 2, 5, 4]}))",
            "(pd.DataFrame({'answer_id': [2, 5]}, index=[1, 7]), pd.DataFrame({'answer_id': [9, 5, 2, 2, 2], 'version': [2, 1, 8, 10, 2], 'score': [5, 3, 4, 1, 3]}, index=[4, 9, 7, 1, 5]))",
            "(pd.DataFrame({'answer_id': [5, 1]}, index=[7, 9]), pd.DataFrame({'answer_id': [8, 8], 'version': [2, 1], 'score': [4, 2]}))",
        ],
        solution=(
            "def solve(answers, reviews):\n"
            "    latest = reviews.sort_values('version').drop_duplicates('answer_id', keep='last')\n"
            "    return answers.merge(latest[['answer_id', 'score']], on='answer_id', how='left')"
        ),
        hints=[
            "Сначала оставь по одной оценке для каждого ID. Самая новая версия может содержать самую низкую оценку.",
            "После sort_values по номеру версии оставь последнюю запись каждого ID через drop_duplicates. Теперь можно применить merge.",
            "Последняя цена каждого товара: latest = prices.sort_values('day').drop_duplicates('sku', keep='last'). В заказах orders.merge(latest[['sku', 'price']], on='sku', how='left') сохранит и товары без цены.",
        ],
    ),
    dict(
        id="pd-unlabeled",
        skill="pd.merge",
        title="Запросы без ручной разметки",
        minutes=6,
        level=2,
        prompt=(
            "В queries есть уникальный query_id и текст text. В labels каждая строка — "
            "оценка запроса одним экспертом. Экспертов может быть несколько. Верни все строки "
            "queries, для которых нет ни одной записи в labels, даже если одинаковый текст "
            "другого запроса уже оценён. Нужен DataFrame с колонками query_id, text в порядке "
            "queries и индексом от 0. В примере останутся запросы 9 и 2."
        ),
        setup="import pandas as pd",
        signature="solve(queries, labels)",
        cases=[
            "(pd.DataFrame({'query_id': [9, 3, 2], 'text': ['hi', 'hi', 'price']}), pd.DataFrame({'query_id': [3, 3, 8], 'expert': ['a', 'b', 'c']}))",
            "(pd.DataFrame({'query_id': [7, 5], 'text': ['cat', 'map']}, index=[6, 3]), pd.DataFrame({'query_id': [1], 'expert': ['q']}))",
            "(pd.DataFrame({'query_id': [9, 1], 'text': ['sun', 'sea']}), pd.DataFrame({'query_id': [1, 9, 1], 'expert': ['a', 'b', 'c']}))",
        ],
        solution=(
            "def solve(queries, labels):\n"
            "    matched = queries.merge(labels[['query_id']], on='query_id', how='left', indicator=True)\n"
            "    missing = matched['_merge'] == 'left_only'\n"
            "    return matched.loc[missing, ['query_id', 'text']].reset_index(drop=True)"
        ),
        hints=[
            "Совпадение проверяй по ID. Любое число оценок больше нуля исключает запрос из очереди.",
            "В merge задай how='left' и indicator=True. В новом столбце _merge отметка left_only означает отсутствие совпадения.",
            "Клиенты без заказов: t = users.merge(orders, on='user_id', how='left', indicator=True). Затем t.loc[t['_merge'] == 'left_only', ['user_id']].",
        ],
    ),
    dict(
        id="pd-relevance-pairs",
        skill="pd.merge",
        title="Релевантность пар запрос–документ",
        minutes=7,
        level=3,
        prompt=(
            "В hits есть результаты поиска с query_id, doc_id и position. В judgments "
            "каждой размеченной паре query_id, doc_id соответствует одна оценка relevance. "
            "Верни только размеченные строки выдачи, добавив оценку. Нулевая оценка тоже "
            "считается разметкой. Сохрани порядок hits и повторы, индекс начни с 0. "
            "Столбцы результата — query_id, doc_id, position, relevance. В примере остаются "
            "строки [2, 7, 1, 0] и [1, 7, 2, 1]."
        ),
        setup="import pandas as pd",
        signature="solve(hits, judgments)",
        cases=[
            "(pd.DataFrame({'query_id': [2, 1, 1], 'doc_id': [7, 9, 7], 'position': [1, 1, 2]}), pd.DataFrame({'query_id': [1, 2, 2], 'doc_id': [7, 7, 9], 'relevance': [1, 0, 2]}))",
            "(pd.DataFrame({'query_id': [8, 3, 8], 'doc_id': [5, 6, 5], 'position': [1, 1, 2]}, index=[7, 9, 1]), pd.DataFrame({'query_id': [3, 8], 'doc_id': [6, 5], 'relevance': [0, 2]}))",
            "(pd.DataFrame({'query_id': [1, 2], 'doc_id': [9, 8], 'position': [1, 1]}), pd.DataFrame({'query_id': [2, 1], 'doc_id': [9, 8], 'relevance': [2, 1]}))",
        ],
        solution=(
            "def solve(hits, judgments):\n"
            "    return hits.merge(judgments, on=['query_id', 'doc_id'], how='inner', sort=False)"
        ),
        hints=[
            "Один и тот же документ может быть полезен для одного запроса и бесполезен для другого. Сравнивай два поля вместе.",
            "Укажи оба ключа в on у merge. Для сохранения только совпавших пар нужен how='inner'.",
            "Оценки матчей по лиге и номеру тура: games.merge(ratings, on=['league', 'round'], how='inner').",
        ],
    ),
]
