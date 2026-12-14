"""Практика визуализации. Импорт каталога не загружает графические библиотеки."""

_PLT = "import matplotlib.pyplot as plt\nimport pandas as pd"
_SNS = _PLT + "\nimport seaborn as sns"

TASKS = [
    dict(
        id="plt-latency",
        skill="plt.axes",
        title="Задержка и длина ответа по дням",
        minutes=8,
        level=1,
        plot=True,
        prompt=(
            "В df по одной записи на день. Верни Figure с двумя подграфиками в указанном "
            "порядке. На первом покажи latency_ms, на втором tokens. На каждом проведи "
            "одну линию по возрастанию day, сохраняя пропуски дней без добавления точек. "
            "Подпиши обе оси X «День», оси Y «Задержка, мс» и «Токены». Шкалы линейные. "
            "В примере для дней 1, 2, 4 получатся задержки 90, 120, 100 и длины 48, 60, 30."
        ),
        setup=_PLT,
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'day': [2, 1, 4], 'latency_ms': [120, 90, 100], 'tokens': [60, 48, 30]}),)",
            "(pd.DataFrame({'day': [8, 3, 5, 1], 'latency_ms': [13, 200, 45, 18], 'tokens': [8, 5, 4, 3]}, index=[6, 0, 1, 4]),)",
            "(pd.DataFrame({'day': [1, 2], 'latency_ms': [31.5, 10.2], 'tokens': [100, 0]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    df = df.sort_values('day')\n"
            "    fig, axes = plt.subplots(2, 1, figsize=(6, 5), layout='constrained')\n"
            "    for ax, col, label in zip(axes, ['latency_ms', 'tokens'], ['Задержка, мс', 'Токены']):\n"
            "        ax.plot(df['day'], df[col], marker='o')\n"
            "        ax.set(xlabel='День', ylabel=label, xticks=df['day'])\n"
            "    return fig"
        ),
        hints=[
            "Сначала упорядочь целые строки таблицы, чтобы задержки и длины остались привязаны к своим дням.",
            "plt.subplots создаёт фигуру и оси. На каждой оси вызови plot и задай xlabel, ylabel через set.",
            "Для двух ценовых рядов fig, (a, b) = plt.subplots(1, 2). Затем a.plot(year, rent) и b.plot(year, sale).",
        ],
    ),
    dict(
        id="plt-learning",
        skill="plt.axes",
        title="Ошибка модели при обучении",
        minutes=7,
        level=2,
        plot=True,
        prompt=(
            "В df есть epoch, split ('train' или 'val') и loss. Для каждой пары epoch, split "
            "есть одна или несколько равновесных оценок разных запусков. Верни Figure с двумя "
            "подграфиками. На первом построй линию среднего loss для train, на втором для val. "
            "В каждом наборе используй только наблюдавшиеся эпохи в порядке возрастания. "
            "Оси X назови «Эпоха», оси Y «Train loss» и «Val loss». Шкалы линейные. "
            "В примере на первой эпохе для train получится 3, для val получится 5."
        ),
        setup=_PLT,
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'epoch': [2, 1, 1, 1, 2], 'split': ['val', 'train', 'val', 'train', 'train'], 'loss': [3., 4., 5., 2., 1.]}),)",
            "(pd.DataFrame({'epoch': [1, 3, 3, 3, 4, 1], 'split': ['train', 'val', 'val', 'train', 'train', 'val'], 'loss': [1., 2., 0., .5, .4, 1.5]}),)",
            "(pd.DataFrame({'epoch': [1, 2, 1, 4, 2], 'split': ['val', 'val', 'train', 'val', 'train'], 'loss': [0.9, 0.7, 0.95, 0.61, 0.8]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    fig, axes = plt.subplots(2, 1, figsize=(6, 5), layout='constrained')\n"
            "    for ax, split in zip(axes, ['train', 'val']):\n"
            "        means = df[df['split'] == split].groupby('epoch')['loss'].mean()\n"
            "        ax.plot(means.index, means.values, marker='o')\n"
            "        ax.set(xlabel='Эпоха', ylabel=split.title() + ' loss', xticks=means.index)\n"
            "    return fig"
        ),
        hints=[
            "Внутри каждой части выборки на одну эпоху должна приходиться ровно одна точка.",
            "Отфильтруй split, затем посчитай groupby по epoch и mean для loss. У полученной Series уже есть подходящий индекс.",
            "Для температуры по часам s = weather.groupby('hour')['temp'].mean(). Координаты линии задаются ax.plot(s.index, s.values).",
        ],
    ),
    dict(
        id="sns-length",
        skill="sns.distributions",
        title="Длина ответов в токенах",
        minutes=6,
        level=1,
        plot=True,
        prompt=(
            "Верни Figure с одной гистограммой длин ответов lengths. Границы числовых "
            "интервалов даны в edges. Все длины попадают в указанный диапазон. Включай "
            "левую границу, правую включи только для последнего интервала. Покажи число "
            "ответов в каждом интервале, в том числе пустом. Подпиши оси «Токены» и «Ответы». "
            "Для длин [0, 1, 2, 4, 6] и границ [0, 2, 4, 6] высоты равны 2, 1, 2."
        ),
        setup=_SNS,
        signature="solve(lengths, edges)",
        cases=[
            "([0, 1, 2, 4, 6], [0, 2, 4, 6])",
            "([1, 3, 3, 9, 14], [0, 2, 5, 8, 15])",
            "([24, 24, 24, 24], [0, 8, 16, 24, 32])",
        ],
        solution=(
            "def solve(lengths, edges):\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.histplot(x=lengths, bins=edges, stat='count', ax=ax)\n"
            "    ax.set(xlabel='Токены', ylabel='Ответы')\n"
            "    return fig"
        ),
        hints=[
            "Передавай точные границы. По одному числу интервалов нельзя восстановить их ширину.",
            "В sns.histplot параметр bins принимает список границ, а stat='count' задаёт счётчик.",
            "Пример возрастных групп разной ширины — sns.histplot(x=ages, bins=[0, 18, 65, 100], ax=ax).",
        ],
    ),
    dict(
        id="sns-latency",
        skill="sns.distributions",
        title="Доли запросов по времени ожидания",
        minutes=7,
        level=2,
        plot=True,
        prompt=(
            "В задержках latency_ms пропуски обозначены None. По известным значениям "
            "построй одну гистограмму, где высота столбца равна доле запросов в интервале, "
            "а сумма высот равна 1. Границы edges включают все известные значения. "
            "Левая граница входит в интервал, правая входит только в последний. "
            "Есть хотя бы одно известное значение. Верни Figure с подписями «Задержка, мс» и «Доля». "
            "В примере из четырёх измеренных задержек две попадают в каждый интервал."
        ),
        setup=_SNS,
        signature="solve(latency_ms, edges)",
        cases=[
            "([5, None, 25, 50, 200], [0, 50, 200])",
            "([10, 20, None, 40, 95], [0, 20, 30, 40, 100])",
            "([None, 1, 1, 1], [0, 2, 3, 10])",
        ],
        solution=(
            "def solve(latency_ms, edges):\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.histplot(x=latency_ms, bins=edges, stat='probability', ax=ax)\n"
            "    ax.set(xlabel='Задержка, мс', ylabel='Доля')\n"
            "    return fig"
        ),
        hints=[
            "Проверь знаменатель и разницу между долей интервала и плотностью при неодинаковой ширине столбцов.",
            "В sns.histplot выбери stat='probability'. Пропущенные значения библиотека исключает.",
            "Доли посылок в трёх весовых категориях можно получить через sns.histplot(x=grams, bins=[0, 100, 500, 2000], stat='probability', ax=ax).",
        ],
    ),
    dict(
        id="sns-decision",
        skill="sns.bars",
        title="Решения разметчиков",
        minutes=6,
        level=1,
        plot=True,
        prompt=(
            "Каждая запись в непустом списке labels — одно решение разметчика. "
            "Все возможные решения перечислены в order. Для каждого решения покажи "
            "его долю среди всех записей. Верни Figure с одной вертикальной столбчатой "
            "диаграммой, порядок слева направо строго по order. Отсутствующим категориям "
            "соответствует столбец высоты 0. Подписи осей «Решение» и «Доля». "
            "В примере доли для keep, edit, reject равны 0.75, 0, 0.25."
        ),
        setup=_SNS,
        signature="solve(labels, order)",
        cases=[
            "(['reject', 'keep', 'keep', 'keep'], ['keep', 'edit', 'reject'])",
            "(['keep', 'edit', 'reject', 'edit', 'keep'], ['reject', 'edit', 'keep'])",
            "(['skip'], ['ok', 'skip', 'retry', 'no'])",
        ],
        solution=(
            "def solve(labels, order):\n"
            "    values = pd.Series(labels).value_counts(normalize=True).reindex(order, fill_value=0)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.barplot(x=order, y=values.to_numpy(), order=order, errorbar=None, ax=ax)\n"
            "    ax.set(xlabel='Решение', ylabel='Доля')\n"
            "    return fig"
        ),
        hints=[
            "Сначала посчитай доли, затем приведи результат к полному списку решений.",
            "Для Series подойдут value_counts(normalize=True) и reindex с fill_value=0. Порядок можно передать в sns.barplot.",
            "Например, counts.reindex(['small', 'medium', 'large'], fill_value=0) добавит недостающие размеры.",
        ],
    ),
    dict(
        id="sns-intent",
        skill="sns.bars",
        title="Доля ручной проверки по интентам",
        minutes=8,
        level=2,
        plot=True,
        prompt=(
            "В df одна строка на запрос, intent — интент, review принимает 1 для ручной "
            "проверки и 0 для автоматического решения. Внутри каждого интента вычисли "
            "долю запросов, отправленных человеку. Верни Figure с одной вертикальной "
            "столбчатой диаграммой в порядке order, с подписями «Интент» и «Доля». "
            "Если в группе нет запросов, покажи столбец высоты 0. Для первого примера "
            "ожидаются высоты 0.5, 1 и 0 по порядку."
        ),
        setup=_SNS,
        signature="solve(df, order)",
        cases=[
            "(pd.DataFrame({'intent': ['chat', 'pay', 'chat'], 'review': [0, 1, 1]}), ['chat', 'pay', 'search'])",
            "(pd.DataFrame({'intent': ['a', 'b', 'b', 'b', 'a'], 'review': [0, 1, 1, 0, 0]}), ['b', 'a'])",
            "(pd.DataFrame({'intent': ['help', 'help'], 'review': [1, 1]}), ['pay', 'help', 'chat'])",
        ],
        solution=(
            "def solve(df, order):\n"
            "    rates = df.groupby('intent')['review'].mean().reindex(order, fill_value=0)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.barplot(x=order, y=rates.to_numpy(), order=order, errorbar=None, ax=ax)\n"
            "    ax.set(xlabel='Интент', ylabel='Доля')\n"
            "    return fig"
        ),
        hints=[
            "У каждой группы свой знаменатель. Внутри группы среднее нулей и единиц равно доле единиц.",
            "Для среднего подойдут groupby и mean. Восстанови order через reindex, затем передай значения в sns.barplot.",
            "Для каждой страны доля активных клиентов равна df.groupby('country')['active'].mean(), если active равно 0 или 1.",
        ],
    ),
    dict(
        id="sns-confusion",
        skill="sns.heatmap",
        title="Матрица ошибок классификатора",
        minutes=9,
        level=2,
        plot=True,
        prompt=(
            "Даны парные списки истинных меток truth и предсказаний pred. Построй одну "
            "тепловую карту числа примеров для каждой пары. Строки сверху вниз — истина, "
            "столбцы слева направо — прогноз. На обеих осях выведи метки в заданном порядке "
            "order, в отсутствующих сочетаниях покажи 0. Подпиши X «Прогноз» и Y «Истина». "
            "Верни Figure. В примере ожидается матрица [[2, 1], [0, 1]]."
        ),
        setup=_SNS,
        signature="solve(truth, pred, order)",
        cases=[
            "(['ok', 'ok', 'error', 'ok'], ['ok', 'error', 'error', 'ok'], ['ok', 'error'])",
            "(['a', 'b', 'a'], ['a', 'a', 'b'], ['b', 'c', 'a'])",
            "(['chat', 'pay', 'pay', 'pay'], ['pay', 'pay', 'pay', 'pay'], ['chat', 'pay'])",
        ],
        solution=(
            "def solve(truth, pred, order):\n"
            "    counts = pd.crosstab(truth, pred).reindex(index=order, columns=order, fill_value=0)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.heatmap(counts, annot=True, fmt='d', ax=ax)\n"
            "    ax.tick_params(axis='y', labelrotation=0)\n"
            "    ax.set(xlabel='Прогноз', ylabel='Истина')\n"
            "    return fig"
        ),
        hints=[
            "Одна ячейка хранит число строк с конкретной парой истинной метки и предсказания.",
            "pd.crosstab создаёт таблицу частот. Примени reindex сразу по двум осям и передай таблицу в sns.heatmap.",
            "Таблица по товарам и странам строится так — pd.crosstab(items, countries).reindex(index=goods, columns=regions, fill_value=0).",
        ],
    ),
    dict(
        id="sns-scores",
        skill="sns.heatmap",
        title="Качество ответов по моделям и темам",
        minutes=10,
        level=3,
        plot=True,
        prompt=(
            "В df одна оценка score от 0 до 1 на каждый ответ модели model по теме topic. "
            "Верни Figure с тепловой картой среднего балла для каждой пары. Строки — "
            "модели в порядке models сверху вниз, столбцы — темы в порядке topics слева "
            "направо. Покажи все метки. Ячейки без оценок оставь пустыми. Цветовая шкала "
            "фиксирована от 0 до 1. Подпиши X «Тема» и Y «Модель». В примере строка B "
            "содержит 0.5 и пропуск, строка A — 0 и 0.75."
        ),
        setup=_SNS,
        signature="solve(df, models, topics)",
        cases=[
            "(pd.DataFrame({'model': ['A', 'A', 'B', 'A'], 'topic': ['math', 'code', 'math', 'code'], 'score': [0., .5, .5, 1.]}), ['B', 'A'], ['math', 'code'])",
            "(pd.DataFrame({'model': ['X', 'Y', 'X'], 'topic': ['food', 'chat', 'food'], 'score': [.2, .6, .4]}), ['X', 'Y'], ['chat', 'sales', 'food'])",
            "(pd.DataFrame({'model': ['B', 'A'], 'topic': ['facts', 'facts'], 'score': [.1, .9]}), ['A', 'C', 'B'], ['facts'])",
        ],
        solution=(
            "def solve(df, models, topics):\n"
            "    table = df.pivot_table(index='model', columns='topic', values='score', aggfunc='mean')\n"
            "    table = table.reindex(index=models, columns=topics)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.heatmap(table, vmin=0, vmax=1, annot=True, ax=ax)\n"
            "    ax.tick_params(axis='y', labelrotation=0)\n"
            "    ax.set(xlabel='Тема', ylabel='Модель')\n"
            "    return fig"
        ),
        hints=[
            "У реальной оценки 0 и отсутствующей оценки разный смысл. Сохрани пропуски после сборки таблицы.",
            "pivot_table позволяет агрегировать дубли. В sns.heatmap зафиксируй нижний и верхний предел через vmin и vmax.",
            "Для баллов студентов по темам можно взять df.pivot_table(index='student', columns='subject', values='mark', aggfunc='mean').",
        ],
    ),
    dict(
        id="plt-monitor",
        skill="plt.axes",
        title="Время до первого токена",
        minutes=8,
        level=2,
        plot=True,
        prompt=(
            "В df по одному замеру ttft_ms на минуту minute. Упорядочь замеры по времени. "
            "Для каждого замера возьми окно из него и двух предыдущих замеров. В начале "
            "используй все уже доступные наблюдения. Верни Figure с двумя линейными "
            "графиками по минутам. Первый показывает среднее в окне, второй — максимум. "
            "Подпиши X «Минута», Y соответственно «Среднее, мс» и «Максимум, мс». "
            "В примере для минут 1, 2, 4, 5 средние равны 30, 45, 40, 50."
        ),
        setup=_PLT,
        signature="solve(df)",
        cases=[
            "(pd.DataFrame({'minute': [5, 2, 4, 1], 'ttft_ms': [60, 60, 30, 30]}),)",
            "(pd.DataFrame({'minute': [8, 10, 3, 5, 6], 'ttft_ms': [10, 20, 80, 100, 35]}),)",
            "(pd.DataFrame({'minute': [2, 1], 'ttft_ms': [4.5, 90.5]}),)",
        ],
        solution=(
            "def solve(df):\n"
            "    df = df.sort_values('minute')\n"
            "    windows = df['ttft_ms'].rolling(3, min_periods=1)\n"
            "    fig, (a, b) = plt.subplots(2, 1, figsize=(6, 5), layout='constrained')\n"
            "    a.plot(df.minute, windows.mean(), marker='o')\n"
            "    b.plot(df.minute, windows.max(), marker='o')\n"
            "    a.set(xlabel='Минута', ylabel='Среднее, мс', xticks=df.minute)\n"
            "    b.set(xlabel='Минута', ylabel='Максимум, мс', xticks=df.minute)\n"
            "    return fig"
        ),
        hints=[
            "Первые два окна короче остальных. Разрыв в номерах минут не меняет число наблюдений в окне.",
            "После сортировки используй rolling с min_periods=1. Из одного окна можно получить разные агрегаты.",
            "Для сглаживания двух последних цен подходит prices.rolling(2, min_periods=1).mean().",
        ],
    ),
    dict(
        id="plt-spend",
        skill="plt.axes",
        title="Расходы на генерацию",
        minutes=9,
        level=2,
        plot=True,
        prompt=(
            "В df каждый вызов модели содержит day, input_tokens и output_tokens. "
            "В prices даны цены за тысячу входных и выходных токенов в рублях в таком "
            "порядке. Собери стоимость вызовов по дням. Верни Figure с двумя подграфиками, "
            "на каждом одна линия по наблюдаемым дням по возрастанию. Подпиши X «День», "
            "Y первого «За день, руб.», второго «Накоплено, руб.». Суммы не округляй. "
            "По первому примеру за дни 1 и 3 потрачено 3 и 2 рубля, накоплено 3 и 5."
        ),
        setup=_PLT,
        signature="solve(df, prices)",
        cases=[
            "(pd.DataFrame({'day': [3, 1, 1], 'input_tokens': [0, 500, 500], 'output_tokens': [500, 250, 0]}), (2, 4))",
            "(pd.DataFrame({'day': [5, 2, 7, 7], 'input_tokens': [4, 300, 7, 0], 'output_tokens': [2, 10, 23, 50]}), (.5, 2.5))",
            "(pd.DataFrame({'day': [1, 3, 6], 'input_tokens': [0, 100, 0], 'output_tokens': [0, 0, 400]}), (0, 6))",
        ],
        solution=(
            "def solve(df, prices):\n"
            "    cost = (df.input_tokens * prices[0] + df.output_tokens * prices[1]) / 1000\n"
            "    daily = cost.groupby(df.day).sum()\n"
            "    fig, (a, b) = plt.subplots(2, 1, figsize=(6, 5), layout='constrained')\n"
            "    a.plot(daily.index, daily, marker='o')\n"
            "    b.plot(daily.index, daily.cumsum(), marker='o')\n"
            "    a.set(xlabel='День', ylabel='За день, руб.', xticks=daily.index)\n"
            "    b.set(xlabel='День', ylabel='Накоплено, руб.', xticks=daily.index)\n"
            "    return fig"
        ),
        hints=[
            "Вход и выход тарифицируются отдельно. Сначала получи затраты за каждый запрос, потом складывай.",
            "Сгруппируй стоимость вызовов через groupby по дню. Вторая серия строится через cumsum уже по упорядоченным суммам.",
            "Вектор [4, 2, 1] после pd.Series([4, 2, 1]).cumsum() превратится в [4, 6, 7].",
        ],
    ),
    dict(
        id="plt-ranking",
        skill="plt.axes",
        title="Сколько фрагментов передать в RAG",
        minutes=10,
        level=3,
        plot=True,
        prompt=(
            "Непустой список ranks содержит позицию первого релевантного документа для "
            "каждого запроса, начиная с 1. Значение 0 означает, что ничего не найдено. "
            "Для каждого уникального K из ks построй две метрики в отдельных подграфиках "
            "одной Figure. Первая линия — доля запросов с попаданием в первые K. Вторая — "
            "среднее обратное место, где за попадание дают 1/rank, иначе 0. Знаменатель "
            "обеих метрик — все запросы. Оси X назови «K», показывай K по возрастанию. "
            "Подписи Y — «HitRate@K» и «MRR@K». При ranks = [1, 2, 0, 4] для K = 2 "
            "получатся 0.5 и 0.375. Верни Figure."
        ),
        setup=_PLT,
        signature="solve(ranks, ks)",
        cases=[
            "([1, 2, 0, 4], [4, 2, 1])",
            "([0, 0], [2, 1, 2])",
            "([7, 3, 3, 1, 5], [5, 7, 2, 9])",
        ],
        solution=(
            "def solve(ranks, ks):\n"
            "    xs = sorted(set(ks))\n"
            "    hits = [sum(0 < r <= k for r in ranks) / len(ranks) for k in xs]\n"
            "    mrr = [sum(1 / r for r in ranks if 0 < r <= k) / len(ranks) for k in xs]\n"
            "    fig, (a, b) = plt.subplots(2, 1, figsize=(6, 5), layout='constrained')\n"
            "    a.plot(xs, hits, marker='o')\n"
            "    b.plot(xs, mrr, marker='o')\n"
            "    a.set(xlabel='K', ylabel='HitRate@K', xticks=xs)\n"
            "    b.set(xlabel='K', ylabel='MRR@K', xticks=xs)\n"
            "    return fig"
        ),
        hints=[
            "Для одного K вручную присвой каждому запросу два балла. Отсутствующий результат получает два нуля.",
            "Подготовь X через sorted(set(ks)). Суммируй вклады успешных запросов, раздели на число всех запросов.",
            "Если из трёх запросов единственное попадание на месте 2, среднее обратное место равно (1/2) / 3.",
        ],
    ),
    dict(
        id="sns-truncation",
        skill="sns.distributions",
        title="Сколько токенов потеряно",
        minutes=6,
        level=1,
        plot=True,
        prompt=(
            "Для каждого запроса из lengths вычисли, сколько токенов не поместилось в "
            "контекст длиной limit. Покажи гистограмму числа запросов по потерянным "
            "токенам, включая нулевые потери. Границы edges покрывают все значения. "
            "В каждом интервале учитывай левый край, в последнем также правый. Верни "
            "Figure с одним графиком, X «Потеряно токенов», Y «Запросы». При lengths "
            "[8, 10, 11, 14] и limit = 10 потери составят [0, 0, 1, 4]."
        ),
        setup=_SNS,
        signature="solve(lengths, limit, edges)",
        cases=[
            "([8, 10, 11, 14], 10, [0, 1, 3, 4])",
            "([128, 129, 135, 200, 250], 128, [0, 1, 8, 32, 128])",
            "([12, 13], 32, [0, 1, 16])",
        ],
        solution=(
            "def solve(lengths, limit, edges):\n"
            "    lost = [max(0, n - limit) for n in lengths]\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.histplot(x=lost, bins=edges, ax=ax)\n"
            "    ax.set(xlabel='Потеряно токенов', ylabel='Запросы')\n"
            "    return fig"
        ),
        hints=[
            "Если текст помещается полностью, он всё равно даёт одно наблюдение.",
            "Ограничь разность снизу нулём с помощью max или clip, затем передай массив в sns.histplot.",
            "При бесплатном лимите 5 минут число платных минут равно max(0, duration - 5).",
        ],
    ),
    dict(
        id="sns-margin",
        skill="sns.distributions",
        title="Разрыв оценок reward-модели",
        minutes=7,
        level=2,
        plot=True,
        prompt=(
            "Для каждой пары ответов в df вычти из оценки выбранного ответа chosen "
            "оценку отклонённого rejected. Пропусти пары без одной из оценок. Покажи "
            "гистограмму долей среди полных пар по границам edges. Интервалы включают "
            "левый край, последний также правый. Границы охватывают все разности, полные "
            "пары есть. Верни Figure с одним графиком, X «Разность оценок», Y «Доля». "
            "В примере разности −1, 0, 2 дают доли 1/3 и 2/3."
        ),
        setup=_SNS,
        signature="solve(df, edges)",
        cases=[
            "(pd.DataFrame({'chosen': [2, 4, 5, None], 'rejected': [3, 4, 3, 1]}), [-2, 0, 2])",
            "(pd.DataFrame({'chosen': [1, None, 0, 5, 2], 'rejected': [None, 2, 3, 3, 1]}), [-3, -1, 0, 1, 4])",
            "(pd.DataFrame({'chosen': [.4, .25], 'rejected': [.4, .5]}), [-1, 0, .5, 1])",
        ],
        solution=(
            "def solve(df, edges):\n"
            "    gap = (df.chosen - df.rejected).dropna()\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.histplot(x=gap, bins=edges, stat='probability', ax=ax)\n"
            "    ax.set(xlabel='Разность оценок', ylabel='Доля')\n"
            "    return fig"
        ),
        hints=[
            "Сохрани исходные пары и знак разности. Нулевой разрыв остаётся полноценным наблюдением.",
            "После вычитания удали пропуски через dropna. Укажи stat='probability' при вызове sns.histplot.",
            "Для разности факта и прогноза выражение (df.actual - df.forecast).dropna() убирает строки, где неизвестно хотя бы одно из двух значений.",
        ],
    ),
    dict(
        id="sns-volume",
        skill="sns.distributions",
        title="Где расходуется бюджет токенов",
        minutes=8,
        level=3,
        plot=True,
        prompt=(
            "Построй гистограмму по длинам ответов lengths. Высота каждого столбца равна "
            "сумме токенов всех ответов в этом интервале. Заданные границы edges покрывают "
            "все длины. Включай левую границу интервала, правую включай только для последнего. "
            "Верни Figure с одной осью X «Длина ответа», Y «Всего токенов». "
            "При lengths = [2, 3, 10, 10] и edges = [0, 5, 10] высоты равны 5 и 20."
        ),
        setup=_SNS,
        signature="solve(lengths, edges)",
        cases=[
            "([2, 3, 10, 10], [0, 5, 10])",
            "([1, 2, 4, 4, 8, 32], [0, 2, 4, 8, 16, 32, 64])",
            "([0, 0, 10, 13], [0, 5, 10, 20])",
        ],
        solution=(
            "def solve(lengths, edges):\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.histplot(x=lengths, weights=lengths, bins=edges, stat='count', ax=ax)\n"
            "    ax.set(xlabel='Длина ответа', ylabel='Всего токенов')\n"
            "    return fig"
        ),
        hints=[
            "Длинный ответ должен внести в свой интервал больше, чем короткий. Сумма всех высот равна сумме длин.",
            "Аргумент weights в sns.histplot определяет вклад каждого наблюдения в интервал.",
            "Выручка по диапазонам возраста покупателя получается через sns.histplot(x=ages, weights=prices, bins=edges, ax=ax).",
        ],
    ),
    dict(
        id="sns-language",
        skill="sns.bars",
        title="Доля языков в корпусе",
        minutes=7,
        level=2,
        plot=True,
        prompt=(
            "В df у каждого фрагмента есть язык lang и число токенов tokens. "
            "Для каждого языка найди его долю в общем числе токенов корпуса. "
            "В order перечислены все возможные языки, в том числе отсутствующие. "
            "Общий объём положителен. Верни Figure с вертикальными столбцами в порядке "
            "order, включая нулевые. Подпиши X «Язык», Y «Доля токенов». "
            "Для первого примера доли составят 0.75, 0.25 и 0."
        ),
        setup=_SNS,
        signature="solve(df, order)",
        cases=[
            "(pd.DataFrame({'lang': ['ru', 'en', 'ru'], 'tokens': [100, 50, 50]}), ['ru', 'en', 'es'])",
            "(pd.DataFrame({'lang': ['en', 'en', 'de', 'ru'], 'tokens': [2, 8, 20, 0]}), ['de', 'ru', 'en'])",
            "(pd.DataFrame({'lang': ['ru'], 'tokens': [15]}), ['fr', 'ru'])",
        ],
        solution=(
            "def solve(df, order):\n"
            "    totals = df.groupby('lang')['tokens'].sum().reindex(order, fill_value=0)\n"
            "    fractions = totals / totals.sum()\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.barplot(x=order, y=fractions.to_numpy(), order=order, errorbar=None, ax=ax)\n"
            "    ax.set(xlabel='Язык', ylabel='Доля токенов')\n"
            "    return fig"
        ),
        hints=[
            "Вклад одной строки зависит от её длины. У всех языков общий знаменатель.",
            "Сгруппируй токены по lang, сложи и приведи индекс к order через reindex.",
            "Для долей отделов в бюджете делят вектор расходов на общие расходы — costs / costs.sum().",
        ],
    ),
    dict(
        id="sns-grounded",
        skill="sns.bars",
        title="Подтверждённые утверждения",
        minutes=8,
        level=2,
        plot=True,
        prompt=(
            "Каждая строка df описывает ответ по теме topic. Из claims проверяемых "
            "утверждений supported подтверждены источниками. Подсчитай долю подтверждённых "
            "утверждений среди всех утверждений каждой темы. Если по теме нет проверяемых "
            "утверждений, покажи 0. Верни Figure с одной вертикальной столбчатой диаграммой "
            "в порядке order. Подпиши X «Тема», Y «Доля с источником». В примере по теме "
            "faq подтверждены 3 утверждения из 5, по теме news — 1 из 1."
        ),
        setup=_SNS,
        signature="solve(df, order)",
        cases=[
            "(pd.DataFrame({'topic': ['faq', 'news', 'faq'], 'claims': [1, 1, 4], 'supported': [1, 1, 2]}), ['faq', 'news'])",
            "(pd.DataFrame({'topic': ['code', 'story', 'code'], 'claims': [4, 0, 2], 'supported': [4, 0, 0]}), ['story', 'code', 'bio'])",
            "(pd.DataFrame({'topic': ['a', 'b', 'b'], 'claims': [0, 2, 2], 'supported': [0, 1, 0]}), ['b', 'a'])",
        ],
        solution=(
            "def solve(df, order):\n"
            "    totals = df.groupby('topic')[['supported', 'claims']].sum().reindex(order, fill_value=0)\n"
            "    rates = totals['supported'] / totals['claims'].clip(lower=1)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.barplot(x=order, y=rates.to_numpy(), order=order, errorbar=None, ax=ax)\n"
            "    ax.set(xlabel='Тема', ylabel='Доля с источником')\n"
            "    return fig"
        ),
        hints=[
            "Ответ с десятью утверждениями весит в десять раз больше ответа с одним утверждением.",
            "Сначала groupby и sum для обоих счётчиков, затем деление. У нулевого знаменателя числитель тоже нулевой.",
            "Доля кликов в регионе равна clicks.sum() / impressions.sum(), когда есть хотя бы один показ.",
        ],
    ),
    dict(
        id="sns-wins",
        skill="sns.bars",
        title="Промпты против базовой версии",
        minutes=8,
        level=3,
        plot=True,
        prompt=(
            "В df каждая строка — парное сравнение промпта variant с базовым ответом. "
            "За outcome='win' дай 1, за 'tie' 0.5, за 'loss' 0. Пропуски исключи из "
            "среднего каждой версии. Если оценок нет, покажи столбец высоты 0. "
            "Верни Figure с одной вертикальной столбчатой диаграммой средних баллов в "
            "порядке order. Подпиши X «Промпт», Y «Средний балл». Для примера ожидаются "
            "баллы 0.75 у B и 0 у A."
        ),
        setup=_SNS,
        signature="solve(df, order)",
        cases=[
            "(pd.DataFrame({'variant': ['A', 'B', 'B', 'B'], 'outcome': ['loss', 'tie', None, 'win']}), ['B', 'A'])",
            "(pd.DataFrame({'variant': ['v1', 'v2', 'v1', 'v3'], 'outcome': ['win', 'tie', 'loss', None]}), ['v3', 'v1', 'v2'])",
            "(pd.DataFrame({'variant': ['x', 'x', 'y'], 'outcome': ['win', 'win', 'loss']}), ['y', 'x', 'z'])",
        ],
        solution=(
            "def solve(df, order):\n"
            "    points = df.outcome.map({'win': 1., 'tie': .5, 'loss': 0.})\n"
            "    means = points.groupby(df.variant).mean().reindex(order).fillna(0)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.barplot(x=order, y=means.to_numpy(), order=order, errorbar=None, ax=ax)\n"
            "    ax.set(xlabel='Промпт', ylabel='Средний балл')\n"
            "    return fig"
        ),
        hints=[
            "Неоценённая пара не увеличивает знаменатель. Оценка loss при этом учитывается.",
            "Задай баллы через map, затем усредни по вариантам. Используй fillna после расчёта средних и восстановления порядка.",
            "В спортивных результатах status.map({'W': 3, 'D': 1, 'L': 0}) оставит пропущенную игру без балла.",
        ],
    ),
    dict(
        id="sns-transitions",
        skill="sns.heatmap",
        title="Переходы между интентами",
        minutes=10,
        level=3,
        plot=True,
        prompt=(
            "В dialogs каждый список содержит интенты одного диалога по порядку. Подсчитай "
            "переходы между соседними репликами внутри диалогов. Верни Figure с тепловой "
            "картой вероятности следующего интента при заданном текущем. Для интента без "
            "исходящих переходов оставь нулевую строку. Порядок строк сверху вниз и столбцов "
            "слева направо задан order. Подпиши X «Далее», Y «Сейчас», покажи все метки. "
            "Цветовая шкала от 0 до 1. В примере строки равны [0.5, 0.5] и [1, 0]."
        ),
        setup=_SNS,
        signature="solve(dialogs, order)",
        cases=[
            "([['a', 'a', 'b'], ['b', 'a']], ['a', 'b'])",
            "([['s', 'p', 's', 'p'], [], ['h'], ['s', 'h']], ['h', 's', 'p'])",
            "([['pay'], ['chat']], ['chat', 'pay'])",
        ],
        solution=(
            "def solve(dialogs, order):\n"
            "    counts = pd.DataFrame(0., index=order, columns=order)\n"
            "    for dialog in dialogs:\n"
            "        for a, b in zip(dialog, dialog[1:]):\n"
            "            counts.loc[a, b] += 1\n"
            "    table = counts.div(counts.sum(axis=1).clip(lower=1), axis=0)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.heatmap(table, vmin=0, vmax=1, annot=True, ax=ax)\n"
            "    ax.tick_params(axis='y', labelrotation=0)\n"
            "    ax.set(xlabel='Далее', ylabel='Сейчас')\n"
            "    return fig"
        ),
        hints=[
            "Последняя реплика не создаёт перехода в следующий диалог. Сумма каждой непустой строки результата равна 1.",
            "Пары соседей собираются через zip. Для построчного деления DataFrame используй div со значением axis=0.",
            "В маршруте ['A', 'B', 'B'] выражение list(zip(path, path[1:])) даёт две пары — A→B и B→B.",
        ],
    ),
    dict(
        id="sns-attention",
        skill="sns.heatmap",
        title="Куда смотрят головы внимания",
        minutes=8,
        level=2,
        plot=True,
        prompt=(
            "В weights [H, Q, K] лежат готовые веса внимания H голов для Q запросов и K "
            "ключей. Верни Figure с тепловой картой средних весов по головам. Строки сверху "
            "вниз соответствуют queries, столбцы слева направо — keys. Выведи эти метки "
            "на осях, подпиши X «Ключ» и Y «Запрос». Цветовая шкала от 0 до 1. В примере "
            "после усреднения первая строка [0.75, 0.25], вторая [0.5, 0.5]."
        ),
        setup=_SNS + "\nimport numpy as np",
        signature="solve(weights, queries, keys)",
        cases=[
            "(np.array([[[1., 0.], [.2, .8]], [[.5, .5], [.8, .2]]]), ['q1', 'q2'], ['k1', 'k2'])",
            "(np.array([[[.2, .4, .4]], [[.4, .4, .2]], [[.6, .2, .2]]]), ['что'], ['это', 'за', 'код'])",
            "(np.array([[[.1, .9], [.5, .5], [.7, .3]]]), ['a', 'b', 'c'], ['x', 'y'])",
        ],
        solution=(
            "def solve(weights, queries, keys):\n"
            "    table = pd.DataFrame(weights.mean(axis=0), index=queries, columns=keys)\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.heatmap(table, vmin=0, vmax=1, annot=True, ax=ax)\n"
            "    ax.tick_params(axis='y', labelrotation=0)\n"
            "    ax.set(xlabel='Ключ', ylabel='Запрос')\n"
            "    return fig"
        ),
        hints=[
            "В результате должно остаться ровно две оси — запросы и ключи. Их размеры могут отличаться.",
            "Усредни через mean по оси голов. Передай подписи в DataFrame или через xticklabels и yticklabels в sns.heatmap.",
            "Если a имеет форму [запуски, модели, метрики], a.mean(axis=0) оставляет таблицу моделей по метрикам.",
        ],
    ),
    dict(
        id="sns-overlap",
        skill="sns.heatmap",
        title="Лексическое сходство запросов и документов",
        minutes=10,
        level=3,
        plot=True,
        prompt=(
            "queries и docs — словари, где ключи служат подписями, а значения содержат "
            "списки токенов. Для каждой пары запрос–документ посчитай размер пересечения "
            "множеств токенов, делённый на размер объединения. При пустом объединении "
            "верни 0. Повторы не влияют на результат. Верни Figure с одной тепловой картой. "
            "Строки сверху вниз идут в порядке queries, столбцы слева направо в порядке docs. "
            "Покажи все метки. Подпиши X «Документ», Y «Запрос». Цветовая шкала от 0 до 1. "
            "В примере сходства запроса q с d2 и d1 равны 1/3 и 1."
        ),
        setup=_SNS,
        signature="solve(queries, docs)",
        cases=[
            "({'q': ['чай', 'мята', 'чай']}, {'d2': ['мята', 'вода'], 'd1': ['мята', 'чай']})",
            "({'b': ['x', 'y'], 'a': []}, {'x': [], 'z': ['y', 'x'], 'y': ['y']})",
            "({'one': ['A', 'a'], 'two': ['b']}, {'doc': ['a', 'a', 'b']})",
        ],
        solution=(
            "def solve(queries, docs):\n"
            "    table = pd.DataFrame(0., index=list(queries), columns=list(docs))\n"
            "    for q, tokens in queries.items():\n"
            "        a = set(tokens)\n"
            "        for d, words in docs.items():\n"
            "            b = set(words)\n"
            "            table.loc[q, d] = len(a & b) / max(1, len(a | b))\n"
            "    fig, ax = plt.subplots(layout='constrained')\n"
            "    sns.heatmap(table, vmin=0, vmax=1, annot=True, ax=ax)\n"
            "    ax.tick_params(axis='y', labelrotation=0)\n"
            "    ax.set(xlabel='Документ', ylabel='Запрос')\n"
            "    return fig"
        ),
        hints=[
            "Удали дубли внутри каждой последовательности и сохрани порядок ключей обоих словарей.",
            "У объектов set операторы & и | дают пересечение и объединение. Построй таблицу, затем передай её в sns.heatmap.",
            "Множества {1, 2} и {2, 3, 4} имеют один общий элемент, четыре разных элемента и сходство 0.25.",
        ],
    ),
]


def _same(actual, expected, message):
    import numpy as np

    a, b = np.asarray(actual), np.asarray(expected)
    if a.shape != b.shape or not np.allclose(a, b, rtol=1e-5, atol=1e-7, equal_nan=True):
        raise AssertionError(message)


def _ticks(axis):
    return [tick.get_text().strip() for tick in axis.get_ticklabels()]


def _columns(ax, reference):
    """Категории проверяем по подписям и центрам. У гистограмм важны границы."""
    from matplotlib.category import UnitData
    from matplotlib.patches import Rectangle

    categorical = isinstance(reference.xaxis.get_units(), UnitData)
    if categorical and _ticks(ax.xaxis) != _ticks(reference.xaxis):
        raise AssertionError("Проверь набор и порядок подписей категорий по оси X.")

    def values(axis):
        bars = []
        for patch in axis.patches:
            if not isinstance(patch, Rectangle) or not patch.get_visible():
                continue
            x, width = patch.get_x(), patch.get_width()
            if width <= 0:
                raise AssertionError("У каждого столбца должна быть положительная ширина.")
            if categorical:
                bars.append((x + width / 2, patch.get_y(), patch.get_height()))
            else:
                bars.append((x, width, patch.get_y(), patch.get_height()))
        return sorted(bars)

    a, b = values(ax), values(reference)
    if len(a) != len(b):
        raise AssertionError("Проверь число столбцов, включая пустые категории или интервалы.")
    if categorical:
        _same([bar[0] for bar in a], ax.get_xticks(), "Совмести столбцы с подписями категорий.")
        _same(
            [bar[1:] for bar in a],
            [bar[1:] for bar in b],
            "Проверь доли по категориям и знаменатель.",
        )
    else:
        _same(
            [bar[:2] for bar in a],
            [bar[:2] for bar in b],
            "Границы интервалов отличаются от заданных.",
        )
        _same(
            [bar[2:] for bar in a],
            [bar[2:] for bar in b],
            "Проверь высоты столбцов и нормировку гистограммы.",
        )


def _heatmap_data(ax):
    import numpy as np
    from matplotlib.collections import QuadMesh

    maps = [m for m in ax.images if m.get_visible()]
    maps.extend(m for m in ax.collections if isinstance(m, QuadMesh) and m.get_visible())
    if len(maps) != 1:
        raise AssertionError("На основной оси нужна одна тепловая карта.")
    m = maps[0]
    data = np.ma.asarray(m.get_array(), dtype=float).filled(np.nan)
    if isinstance(m, QuadMesh):
        rows, cols = m.get_coordinates().shape[:2]
        data = data.reshape(rows - 1, cols - 1)
    return data, m.get_clim()


def _heatmap(ax, reference):
    if _ticks(ax.xaxis) != _ticks(reference.xaxis) or _ticks(ax.yaxis) != _ticks(reference.yaxis):
        raise AssertionError("Проверь подписи и порядок строк и столбцов тепловой карты.")
    data, limits = _heatmap_data(ax)
    target, target_limits = _heatmap_data(reference)
    _same(data, target, "Проверь значения ячеек. Пропуски и нулевые оценки различаются.")
    # Для непрерывных оценок в заданиях задана общая шкала. Для числа ошибок она свободна.
    if reference.get_ylabel() != "Истина":
        _same(limits, target_limits, "Для сравнения оценок нужна цветовая шкала от 0 до 1.")


def check_figure(actual, expected):
    """Проверить семантику графика независимо от палитры, шрифта и размера фигуры."""
    from matplotlib.figure import Figure

    if not isinstance(actual, Figure):
        raise AssertionError("Верни объект Figure из Matplotlib.")

    def panels(fig):
        return [ax for ax in fig.axes if ax.get_label() != "<colorbar>" and ax.get_visible()]

    axes, targets = panels(actual), panels(expected)
    if len(axes) != len(targets):
        raise AssertionError(f"Ожидается подграфиков без цветовой шкалы — {len(targets)}.")
    for i, (ax, ref) in enumerate(zip(axes, targets), 1):
        for kind, axis, other in (("X", ax.xaxis, ref.xaxis), ("Y", ax.yaxis, ref.yaxis)):
            if not ax.axison or not axis.get_visible() or not axis.label.get_visible():
                raise AssertionError(f"График {i}. Покажи ось {kind} и её подпись.")
            if axis.get_label_text().strip().casefold() != other.get_label_text().casefold():
                raise AssertionError(f"График {i}. Подпиши ось {kind} «{other.get_label_text()}».")
            if axis.get_scale() != other.get_scale() or axis.get_inverted() != other.get_inverted():
                raise AssertionError(f"График {i}. Проверь шкалу и направление оси {kind}.")
        if ref.lines:
            lines = [line for line in ax.lines if line.get_visible()]
            if len(lines) != 1 or lines[0].get_linestyle() == "None":
                raise AssertionError(f"График {i}. На этом подграфике нужна ровно одна линия.")
            _same(
                lines[0].get_xydata(),
                ref.lines[0].get_xydata(),
                f"График {i}. Проверь X, порядок точек и соответствующие значения Y.",
            )
        elif ref.patches:
            _columns(ax, ref)
        else:
            _heatmap(ax, ref)
