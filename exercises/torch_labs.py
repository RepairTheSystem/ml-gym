"""Упражнения по PyTorch. Первый пример каждой задачи доступен ученику."""

TASKS = [
    dict(
        id="torch-btd",
        skill="torch.shapes",
        title="Эмбеддинги токенов для свёртки",
        minutes=8,
        level=1,
        prompt=(
            "В x формы [B, T, D] лежат B текстов по T токенов. У каждого токена D признаков. "
            "Следующий слой ждёт [B, D, T]. Верни тензор того же типа, "
            "где результат[b, d, t] равен x[b, t, d]. Сохрани все три оси, даже если B = 1. "
            "Для [[[1, 2], [3, 4], [5, 6]]] получится [[[1, 3, 5], [2, 4, 6]]]."
        ),
        setup="import torch",
        signature="solve(x)",
        cases=[
            "(torch.tensor([[[1, 2], [3, 4], [5, 6]]]),)",
            "(torch.arange(24, dtype=torch.float32).reshape(2, 3, 4),)",
            "(torch.arange(6, dtype=torch.float64).reshape(2, 1, 3),)",
            "(torch.arange(12).reshape(2, 3, 2).transpose(0, 1),)",
        ],
        solution="def solve(x):\n    return x.transpose(1, 2)",
        hints=[
            "Проследи, на какое место переходит каждый признак одного токена. Ось текстов остаётся на месте.",
            "У тензора есть метод transpose, который меняет местами две указанные оси.",
            "Чтобы поменять местами длину и ширину в [B, C, H, W], достаточно image.transpose(2, 3).",
        ],
    ),
    dict(
        id="torch-images",
        skill="torch.shapes",
        title="Фотографии объявлений",
        minutes=5,
        level=1,
        prompt=(
            "Фотографии поступают в формате [N, H, W, C]. Подготовь тензор [N, C, H, W] "
            "для модели. Число каналов C может равняться 1, 3 или 4. Сохрани тип данных "
            "и положение каждого пикселя. Для одного изображения с двумя пикселями "
            "[[[[1, 2, 3], [4, 5, 6]]]] получатся три канала [[[[1, 4]], [[2, 5]], [[3, 6]]]]."
        ),
        setup="import torch",
        signature="solve(images)",
        cases=[
            "(torch.tensor([[[[1, 2, 3], [4, 5, 6]]]], dtype=torch.uint8),)",
            "(torch.arange(12, dtype=torch.float32).reshape(2, 3, 2, 1),)",
            "(torch.arange(48, dtype=torch.float64).reshape(2, 2, 3, 4),)",
        ],
        solution="def solve(images):\n    return images.permute(0, 3, 1, 2)",
        hints=[
            "Запиши номера исходных осей над буквами N, H, W, C. Прочитай их в порядке, нужном модели.",
            "Метод permute принимает номера старых осей в новом порядке.",
            "Например, t.permute(2, 0, 1) превращает [T, D, B] в [B, T, D].",
        ],
    ),
    dict(
        id="torch-heads",
        skill="torch.shapes",
        title="Головы внимания",
        minutes=8,
        level=2,
        prompt=(
            "У каждого токена в x формы [B, T, F] признаки записаны блоками по головам. "
            "Число голов heads = H положительно, F делится на H, D = F / H. "
            "Верни тензор того же типа формы [B, H, T, D]. Голова h получает признаки "
            "с h·D до (h+1)·D, правая граница исключена. При H = 2 и x = "
            "[[[1, 2, 3, 4], [5, 6, 7, 8]]] ожидается [[[[1, 2], [5, 6]], [[3, 4], [7, 8]]]]."
        ),
        setup="import torch",
        signature="solve(x, heads)",
        cases=[
            "(torch.tensor([[[1, 2, 3, 4], [5, 6, 7, 8]]]), 2)",
            "(torch.arange(36, dtype=torch.float32).reshape(2, 3, 6), 3)",
            "(torch.arange(6, dtype=torch.float64).reshape(2, 1, 3), 1)",
            "(torch.arange(24).reshape(2, 4, 3).transpose(1, 2), 4)",
        ],
        solution=(
            "def solve(x, heads):\n"
            "    b, t, f = x.shape\n"
            "    return x.reshape(b, t, heads, f // heads).transpose(1, 2)"
        ),
        hints=[
            "Сначала раздели признаки внутри каждого токена на блоки. Затем перемести ось голов перед осью токенов.",
            "Используй reshape для разбиения одной оси и transpose для обмена двух осей.",
            "Для трёх пар координат в [B, 6] запись x.reshape(B, 3, 2) даёт [B, 3, 2].",
        ],
    ),
    dict(
        id="torch-energy",
        skill="torch.autograd",
        title="Градиент штрафа за большие веса",
        minutes=5,
        level=1,
        prompt=(
            "У вещественного тензора x включён расчёт градиентов. Штраф L равен сумме "
            "квадратов всех элементов x. С помощью автоматического дифференцирования "
            "найди производную L по x. Верни тензор той же формы и типа, что x. "
            "Учитывай только текущий вызов функции. Для x = [3., -2.] ответ [6., -4.]."
        ),
        setup="import torch",
        signature="solve(x)",
        cases=[
            "(torch.tensor([3., -2.], requires_grad=True),)",
            "(torch.tensor([[0., -1.5], [2., 0.25]], dtype=torch.float64, requires_grad=True),)",
            "(torch.tensor(0.5, requires_grad=True),)",
            "(torch.tensor([0., 0., 0.], requires_grad=True),)",
        ],
        solution=(
            "def solve(x):\n"
            "    loss = (x ** 2).sum()\n"
            "    return torch.autograd.grad(loss, x)[0]"
        ),
        hints=[
            "Сначала получи один скаляр с сохранённой связью с x. Извлечение числа Python прервёт эту связь.",
            "torch.autograd.grad возвращает кортеж производных и не добавляет их в поле .grad.",
            "Для суммы кубов y = (z ** 3).sum() производная по z равна torch.autograd.grad(y, z)[0].",
        ],
    ),
    dict(
        id="torch-linear-grad",
        skill="torch.autograd",
        title="Градиент линейной модели",
        minutes=7,
        level=2,
        prompt=(
            "Даны признаки x [B, D], цели y [B] и веса w [D] с включённым расчётом "
            "градиентов. Прогноз для строки равен её скалярному произведению с w. "
            "Потеря — средний квадрат ошибки по B объектам. Через автоматическое "
            "дифференцирование верни градиент текущей потери по w формы [D] и типа w. "
            "При x = [[1., 0.], [1., 2.]], y = [1., 2.], w = [1., 1.] ответ [1., 2.]."
        ),
        setup="import torch",
        signature="solve(x, y, w)",
        cases=[
            "(torch.tensor([[1., 0.], [1., 2.]]), torch.tensor([1., 2.]), torch.tensor([1., 1.], requires_grad=True))",
            "(torch.tensor([[1., -2., 3.]]), torch.tensor([-1.]), torch.tensor([0.5, 1., 0.], requires_grad=True))",
            "(torch.tensor([[2.], [0.], [-1.]], dtype=torch.float64), torch.tensor([0., 5., 1.], dtype=torch.float64), torch.tensor([2.], dtype=torch.float64, requires_grad=True))",
            "(torch.eye(2), torch.tensor([1., -1.]), torch.tensor([1., -1.], requires_grad=True))",
        ],
        solution=(
            "def solve(x, y, w):\n"
            "    loss = ((x @ w - y) ** 2).mean()\n"
            "    return torch.autograd.grad(loss, w)[0]"
        ),
        hints=[
            "Проверь размер прогноза перед вычитанием целей. Пара форм [B, 1] и [B] породит матрицу ошибок [B, B].",
            "Оператор @ даёт прогнозы. Для скалярного loss запроси torch.autograd.grad по весам.",
            "Например, для средней абсолютной ошибки смещения b можно взять l = (y - b).abs().mean() и затем torch.autograd.grad(l, b)[0].",
        ],
    ),
    dict(
        id="torch-bpr-grad",
        skill="torch.autograd",
        title="Как сдвинуть эмбеддинг пользователя",
        minutes=10,
        level=3,
        prompt=(
            "В каждой строке u, pos, neg формы [B, D] лежат эмбеддинги пользователя, "
            "выбранного и пропущенного товара. Для u включён расчёт градиентов. "
            "Скор товара равен скалярному произведению с пользователем той же строки. "
            "BPR-потеря равна среднему по батчу от ln(1 + exp(s_neg − s_pos)). "
            "Через автоматическое дифференцирование верни её градиент по u формы [B, D] и типа u. "
            "Разность скоров может достигать ±1000. Для u = [[1., 1.]], pos = [[1., 0.]], "
            "neg = [[0., 1.]] ответ [[-0.5, 0.5]]."
        ),
        setup="import torch",
        signature="solve(u, pos, neg)",
        cases=[
            "(torch.tensor([[1., 1.]], requires_grad=True), torch.tensor([[1., 0.]]), torch.tensor([[0., 1.]]))",
            "(torch.tensor([[1., 2.], [-1., 0.]], dtype=torch.float64, requires_grad=True), torch.tensor([[2., 0.], [0., 1.]], dtype=torch.float64), torch.tensor([[0., 0.], [2., 1.]], dtype=torch.float64))",
            "(torch.tensor([[1000.], [-1000.], [0.]], requires_grad=True), torch.zeros(3, 1), torch.ones(3, 1))",
        ],
        solution=(
            "def solve(u, pos, neg):\n"
            "    gap = (u * (neg - pos)).sum(dim=1)\n"
            "    loss = torch.nn.functional.softplus(gap).mean()\n"
            "    return torch.autograd.grad(loss, u)[0]"
        ),
        hints=[
            "Нужна одна разность скоров на строку. При больших положительных числах прямое вычисление экспоненты может переполниться.",
            "В torch.nn.functional есть устойчивая функция softplus. По скалярной средней потере запроси torch.autograd.grad.",
            "Для одного положительного примера с логитом z логистическая потеря равна torch.nn.functional.softplus(-z).",
        ],
    ),
    dict(
        id="torch-history",
        skill="torch.mask",
        title="Эмбеддинг текста без padding",
        minutes=7,
        level=2,
        prompt=(
            "x — вещественные векторы токенов [B, T, D]. В attention_mask [B, T] значение "
            "True означает настоящий токен. Позиции padding могут содержать произвольные "
            "конечные числа. Для каждого текста сложи векторы настоящих токенов и раздели "
            "сумму на их число. Верни тензор [B, D] типа x. Для пустого текста, в том числе "
            "при T = 0, нужен нулевой вектор. Если x = [[[1., 2.], [9., 8.], [3., 6.]]] "
            "и attention_mask = [[True, False, True]], "
            "результат равен [[2., 4.]]."
        ),
        setup="import torch",
        signature="solve(x, attention_mask)",
        cases=[
            "(torch.tensor([[[1., 2.], [9., 8.], [3., 6.]]]), torch.tensor([[True, False, True]]))",
            "(torch.arange(12, dtype=torch.float64).reshape(2, 3, 2), torch.tensor([[False, False, False], [False, True, False]]))",
            "(torch.tensor([[[-2.]], [[1.]]]), torch.tensor([[True], [False]]))",
            "(torch.empty(2, 0, 3), torch.empty(2, 0, dtype=torch.bool))",
        ],
        solution=(
            "def solve(x, attention_mask):\n"
            "    total = (x * attention_mask.unsqueeze(-1)).sum(dim=1)\n"
            "    count = attention_mask.sum(dim=1, keepdim=True).clamp_min(1)\n"
            "    return total / count"
        ),
        hints=[
            "У каждого текста свой делитель. Для пустой строки сумма равна нулю, поэтому делитель можно заменить единицей.",
            "Расширь маску через unsqueeze. Для счётчика сохрани ось через keepdim=True и ограничь его снизу через clamp_min.",
            "Если каждому объекту [N, D] соответствует вес [N], то x * weights[:, None] применит его ко всем D признакам.",
        ],
    ),
    dict(
        id="torch-best",
        skill="torch.mask",
        title="Лучшая новая рекомендация",
        minutes=6,
        level=2,
        prompt=(
            "scores [B, N] содержит конечные вещественные оценки товаров, N ≥ 1. "
            "В seen [B, N] значение True отмечает уже просмотренный товар. Верни для каждого "
            "пользователя индекс лучшего из оставшихся товаров, начиная с 0. При равенстве "
            "возьми меньший индекс, при отсутствии кандидатов верни −1. Нужен тензор "
            "torch.int64 формы [B]. Для scores = [[0., -2., -1.]] и seen = "
            "[[True, False, False]] получится [2]."
        ),
        setup="import torch",
        signature="solve(scores, seen)",
        cases=[
            "(torch.tensor([[0., -2., -1.]]), torch.tensor([[True, False, False]]))",
            "(torch.tensor([[9., 9., 9.], [1., 3., 2.], [-3., -4., -8.]]), torch.tensor([[True, False, False], [True, True, True], [False, False, False]]))",
            "(torch.tensor([[-2.], [5.]], dtype=torch.float64), torch.tensor([[False], [True]]))",
        ],
        solution=(
            "def solve(scores, seen):\n"
            "    best = scores.masked_fill(seen, -torch.inf).argmax(dim=1)\n"
            "    return best.masked_fill(seen.all(dim=1), -1)"
        ),
        hints=[
            "Нулевая оценка может оказаться выше всех допустимых. Выбери значение, которое уступит любой конечной оценке.",
            "Используй masked_fill до argmax. Отдельно проверь строки, где вся маска истинна.",
            "Например, distances.masked_fill(forbidden, torch.inf).argmin(dim=1) исключает запрещённые точки при поиске ближайшей.",
        ],
    ),
    dict(
        id="torch-probabilities",
        skill="torch.mask",
        title="Веса внимания по разрешённым токенам",
        minutes=9,
        level=3,
        prompt=(
            "В logits [B, N] лежат оценки внимания к N токенам для B запросов. Значения "
            "вещественные от −1000 до 1000, N ≥ 1. В маске available [B, N] значение "
            "True разрешает смотреть на токен. Разрешённым токенам назначь веса, "
            "пропорциональные экспонентам их оценок, с суммой 1 "
            "внутри строки. Остальным присвой 0. Для строки без разрешённых токенов верни "
            "одни нули. Сохрани форму и тип logits. Для [[2., 10., 2.]] и маски "
            "[[True, False, True]] ответ [[0.5, 0., 0.5]]."
        ),
        setup="import torch",
        signature="solve(logits, available)",
        cases=[
            "(torch.tensor([[2., 10., 2.]]), torch.tensor([[True, False, True]]))",
            "(torch.tensor([[1000., 999., -1.], [5., 4., 3.], [1000., -1000., -999.]], dtype=torch.float64), torch.tensor([[True, True, True], [False, False, False], [False, True, True]]))",
            "(torch.tensor([[1.], [-5.]]), torch.tensor([[False], [True]]))",
            "(torch.tensor([[-1000., 1000., 999.]]), torch.tensor([[True, False, True]]))",
        ],
        solution=(
            "def solve(logits, available):\n"
            "    scores = logits.masked_fill(~available, -torch.inf)\n"
            "    scores = scores.masked_fill(~available.any(dim=1, keepdim=True), 0.)\n"
            "    return scores.softmax(dim=1).masked_fill(~available, 0.)"
        ),
        hints=[
            "Исключи запрещённые токены до нормировки. Реши отдельно, как избежать неопределённости при пустой строке.",
            "masked_fill и softmax помогут с обычными строками. Пустые можно временно заполнить конечными значениями, затем обнулить их вероятности.",
            "Для распределения по трём классам torch.softmax(torch.tensor([1000., 999., 998.]), dim=0) сохраняет конечные значения.",
        ],
    ),
    dict(
        id="torch-shift",
        skill="torch.shapes",
        title="Логиты следующего токена",
        minutes=5,
        level=2,
        prompt=(
            "Логиты x [B, T, V] на позиции t предсказывают токен t+1. Для последней "
            "позиции в каждом тексте нет цели. Исключи её и верни одну матрицу "
            "[B·(T−1), V] того же типа. Сначала идут все позиции первого текста, затем "
            "второго и т. д. При T = 1 верни ноль строк. Для [[[1, 2], [3, 4]], "
            "[[5, 6], [7, 8]]] нужны строки [[1, 2], [5, 6]]."
        ),
        setup="import torch",
        signature="solve(x)",
        cases=[
            "(torch.tensor([[[1, 2], [3, 4]], [[5, 6], [7, 8]]]),)",
            "(torch.arange(24, dtype=torch.float32).reshape(2, 4, 3),)",
            "(torch.ones(3, 1, 2, dtype=torch.float64),)",
            "(torch.arange(12).reshape(1, 3, 4).transpose(1, 2),)",
        ],
        solution="def solve(x):\n    return x[:, :-1, :].reshape(-1, x.shape[-1])",
        hints=[
            "У каждой строки батча свой последний токен. Обрежь последовательности до их объединения.",
            "Используй срез по времени и reshape, сохрани размер словаря по последней оси.",
            "Пиксели из тензора [N, H, W, 3] можно собрать в таблицу цветов через rgb.reshape(-1, 3).",
        ],
    ),
    dict(
        id="torch-windows",
        skill="torch.shapes",
        title="Перекрывающиеся окна контекста",
        minutes=9,
        level=3,
        prompt=(
            "Разбей эмбеддинги x [B, T, D] на полные окна длины width с шагом stride. "
            "Первое окно начинается с 0. Неполный хвост отбрось. Верни тензор типа x "
            "формы [B, число окон, width, D]. Дано 1 ≤ width ≤ T, stride ≥ 1. "
            "Для [[[1], [2], [3], [4]]] при ширине 3 и шаге 1 нужны "
            "[[[[1], [2], [3]], [[2], [3], [4]]]]."
        ),
        setup="import torch",
        signature="solve(x, width, stride)",
        cases=[
            "(torch.arange(1, 5).reshape(1, 4, 1), 3, 1)",
            "(torch.arange(36, dtype=torch.float32).reshape(2, 6, 3), 3, 2)",
            "(torch.ones(1, 2, 5, dtype=torch.float64), 2, 3)",
        ],
        solution="def solve(x, width, stride):\n    return x.unfold(1, width, stride).transpose(-1, -2)",
        hints=[
            "Для каждого начала окна проверь, хватает ли токенов до конца текста.",
            "Метод unfold добавляет ось внутри окна в конец результата. Сверь полученный порядок осей с условием.",
            "torch.arange(5).unfold(0, 2, 2) даёт [[0, 1], [2, 3]]. Числу 4 не хватило пары.",
        ],
    ),
    dict(
        id="torch-saliency",
        skill="torch.autograd",
        title="Влияние токенов на оценку классификатора",
        minutes=8,
        level=2,
        prompt=(
            "Даны эмбеддинги x [B, T, D] с включённым расчётом градиентов и веса w [D]. "
            "Скор текста равен скалярному произведению w со средним вектором его T токенов, T ≥ 1. "
            "Через автоматическое дифференцирование найди градиент суммы скоров батча "
            "по x. Для каждого токена верни скалярное произведение его вектора с его "
            "градиентом. Ответ [B, T] типа x. Для [[[2., 0.], [0., 4.]]] и w = [1., -1.] "
            "получится [[1., -2.]]."
        ),
        setup="import torch",
        signature="solve(x, w)",
        cases=[
            "(torch.tensor([[[2., 0.], [0., 4.]]], requires_grad=True), torch.tensor([1., -1.]))",
            "(torch.arange(12, dtype=torch.float64).reshape(2, 3, 2).requires_grad_(), torch.tensor([0.5, -2.], dtype=torch.float64))",
            "(torch.tensor([[[1.]], [[-1.]]], requires_grad=True), torch.tensor([3.]))",
        ],
        solution=(
            "def solve(x, w):\n"
            "    scores = x.mean(dim=1) @ w\n"
            "    grad = torch.autograd.grad(scores.sum(), x)[0]\n"
            "    return (x * grad).sum(dim=-1)"
        ),
        hints=[
            "Среднее вычисляется по токенам одного текста. Для градиента нужен один скаляр на весь батч.",
            "Вызови torch.autograd.grad для суммы скоров. Последнюю ось произведения x и градиента сверни через sum.",
            "При y = z.square().sum() вклад каждой координаты строится как z * torch.autograd.grad(y, z)[0].",
        ],
    ),
    dict(
        id="torch-contrastive",
        skill="torch.autograd",
        title="Градиент поиска по батчу",
        minutes=10,
        level=3,
        prompt=(
            "В queries и docs формы [B, D] строка i запроса соответствует документу i. "
            "Остальные документы — негативы. Оценка пары равна скалярному произведению. "
            "Для каждого запроса вероятность документа пропорциональна экспоненте его оценки. "
            "Потеря равна среднему по B отрицательных натуральных логарифмов вероятностей "
            "правильных документов. Используй автоматическое дифференцирование и верни "
            "градиент по queries той же формы и типа. Градиенты для queries включены. "
            "Если queries = [[0.], [0.]], docs = [[1.], [-1.]], ответ [[-0.5], [0.5]]."
        ),
        setup="import torch",
        signature="solve(queries, docs)",
        cases=[
            "(torch.zeros(2, 1, requires_grad=True), torch.tensor([[1.], [-1.]]))",
            "(torch.tensor([[1., 0.], [2., 3.], [0., -1.]], dtype=torch.float64, requires_grad=True), torch.tensor([[0., 1.], [2., 4.], [1., 5.]], dtype=torch.float64))",
            "(torch.ones(1, 3, requires_grad=True), torch.tensor([[4., -1., 2.]]))",
            "(torch.tensor([[1000.], [-1000.]], requires_grad=True), torch.tensor([[-1.], [1.]]))",
        ],
        solution=(
            "def solve(queries, docs):\n"
            "    scores = queries @ docs.T\n"
            "    labels = torch.arange(len(queries), device=queries.device)\n"
            "    loss = torch.nn.functional.cross_entropy(scores, labels)\n"
            "    return torch.autograd.grad(loss, queries)[0]"
        ),
        hints=[
            "Собери квадратную таблицу всех пар. Для каждой строки индекс верного класса лежит на диагонали.",
            "torch.nn.functional.cross_entropy принимает исходные логиты и индексы целевых классов. Для производной используй torch.autograd.grad.",
            "Для батча из двух примеров с верными классами 2 и 0 метки задаются как torch.tensor([2, 0]).",
        ],
    ),
    dict(
        id="torch-causal",
        skill="torch.mask",
        title="Доступ к прошлым токенам",
        minutes=8,
        level=2,
        prompt=(
            "lengths [B] — длины текстов, дополненных справа до width. Дано 0 ≤ длина ≤ width. "
            "Верни булев тензор [B, width, width]. Ячейка [b, i, j] истинна, если i и j — "
            "настоящие токены текста b и токен i может смотреть на j, то есть j ≤ i. "
            "Для lengths = [2] и width = 3 получатся строки [True, False, False], "
            "[True, True, False] и [False, False, False] в одном батче."
        ),
        setup="import torch",
        signature="solve(lengths, width)",
        cases=[
            "(torch.tensor([2]), 3)",
            "(torch.tensor([0, 4, 1]), 4)",
            "(torch.tensor([0, 1]), 1)",
            "(torch.tensor([0, 0]), 0)",
        ],
        solution=(
            "def solve(lengths, width):\n"
            "    pos = torch.arange(width, device=lengths.device)\n"
            "    valid = pos[None, :] < lengths[:, None]\n"
            "    causal = pos[None, :] <= pos[:, None]\n"
            "    return valid[:, :, None] & valid[:, None, :] & causal"
        ),
        hints=[
            "Сначала построй разрешения для полного текста. Затем выключи и строки, и столбцы дополнения.",
            "Создай индексы через torch.arange. Формы [1, T] и [T, 1] дают попарные сравнения без цикла.",
            "Для номеров групп g выражение g[:, None] == g[None, :] отмечает пары объектов одной группы.",
        ],
    ),
    dict(
        id="torch-last",
        skill="torch.mask",
        title="Последнее непустое состояние",
        minutes=8,
        level=3,
        prompt=(
            "Верни из x [B, T, D] по одному вектору на текст. Бери самый правый токен, "
            "отмеченный True в valid [B, T]. Маска может содержать пропуски в начале, "
            "середине и конце. При отсутствии токенов верни нулевой вектор. T ≥ 1. "
            "Форма результата [B, D], тип как у x. Для [[[4.], [9.], [2.]]] и "
            "[[False, True, False]] ответ [[9.]]."
        ),
        setup="import torch",
        signature="solve(x, valid)",
        cases=[
            "(torch.tensor([[[4.], [9.], [2.]]]), torch.tensor([[False, True, False]]))",
            "(torch.arange(24, dtype=torch.float64).reshape(3, 4, 2), torch.tensor([[True, False, True, False], [False, False, False, False], [False, False, False, True]]))",
            "(torch.tensor([[[2., 3.]], [[4., 5.]]]), torch.tensor([[True], [False]]))",
        ],
        solution=(
            "def solve(x, valid):\n"
            "    rows = torch.arange(len(x), device=x.device)\n"
            "    positions = torch.arange(x.shape[1], device=x.device)\n"
            "    last = torch.where(valid, positions, -1).amax(dim=1)\n"
            "    return x[rows, last].masked_fill((last < 0)[:, None], 0)"
        ),
        hints=[
            "Из-за пропусков число токенов не определяет позицию последнего. Найди максимальный допустимый номер.",
            "Через torch.where замени индексы пустых позиций на −1 и возьми максимум по времени. Обработай случай, когда максимум равен −1.",
            "Запись vectors[torch.arange(2), torch.tensor([1, 0])] берёт второй вектор первой строки и первый вектор второй.",
        ],
    ),
]
