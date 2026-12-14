"""One process per exercise submission. Input and result use JSON only."""

import ast
import base64
import contextlib
import io
import json
from pathlib import Path
import sys
import traceback


class Log(io.StringIO):
    """Cap writes as they arrive, including repeated prints inside loops."""

    visible = False

    def write(self, text):
        length = len(text)
        if not self.visible:
            return length
        room = 12_000 - self.tell()
        if room > 0:
            super().write(text[:room])
            if length > room:
                super().write("\n…")
        return length


class Preview:
    def __init__(self):
        self.outputs = []
        self.figures = set()
        self.visible = True

    def display(self, *values):
        pd = sys.modules.get("pandas")
        figures = sys.modules.get("matplotlib.figure")
        for value in values:
            if not self.visible or len(self.outputs) >= 8:
                return
            if pd and isinstance(value, (pd.DataFrame, pd.Series)):
                frame = value.to_frame() if isinstance(value, pd.Series) else value
                sample = frame.iloc[:20, :10]
                columns = [str(sample.index.name or "index")] + list(map(str, sample.columns))
                self.outputs.append(
                    dict(
                        kind="table",
                        columns=[v[:80] for v in columns],
                        rows=[[str(v)[:120] for v in row] for row in sample.itertuples(name=None)],
                    )
                )
                if sample.shape != frame.shape:
                    self.text(f"Показан фрагмент таблицы. Полный размер {frame.shape}.")
            elif figures and isinstance(value, figures.Figure):
                self.image(value)
            else:
                self.text(str(value))

    def text(self, value):
        self.outputs.append(dict(kind="text", text=value[:4000]))

    def image(self, fig):
        if id(fig) in self.figures or len(self.figures) >= 2:
            return
        self.figures.add(id(fig))
        buffer = io.BytesIO()
        # Bound both rendering dimensions and the encoded payload.
        width, height = fig.get_size_inches()
        dpi = min(110, 1120 / max(width, 0.01), 780 / max(height, 0.01))
        fig.savefig(buffer, format="png", dpi=dpi)
        if buffer.tell() > 1_200_000:
            self.text("График слишком большой. Уменьши размер изображения.")
        else:
            self.outputs.append(
                dict(kind="image", data=base64.b64encode(buffer.getvalue()).decode())
            )

    def finish(self):
        plt = sys.modules.get("matplotlib.pyplot")
        if plt:
            for number in plt.get_fignums()[:2]:
                self.display(plt.figure(number))
            plt.close("all")
        self.visible = False


class Mismatch(Exception):
    def __init__(self, kind, message):
        self.kind = kind
        super().__init__(message)


def compare(actual, expected, public, check_figure):
    if actual is None:
        raise Mismatch("type", "Функция вернула None. Проверь, есть ли return с результатом.")
    if check_figure:
        from matplotlib.figure import Figure

        if not isinstance(actual, Figure):
            raise Mismatch("figure", "Верни объект matplotlib.figure.Figure.")
        try:
            check_figure(actual, expected)
        except AssertionError as exc:
            raise Mismatch(
                "figure",
                str(exc)[:400]
                if public and str(exc)
                else "Проверь оси, подписи и данные графика на других входах.",
            ) from exc
        return

    import numpy as np

    pd = sys.modules.get("pandas")
    torch = sys.modules.get("torch")
    pandas_result = pd and isinstance(expected, (pd.Series, pd.DataFrame))
    tensor_result = torch and isinstance(expected, torch.Tensor)
    if pandas_result or tensor_result:
        if not isinstance(actual, type(expected)):
            raise Mismatch(
                "type", f"Ожидается {type(expected).__name__}, получено {type(actual).__name__}."
            )
    else:
        try:
            actual, expected = np.asarray(actual), np.asarray(expected)
        except (ValueError, TypeError) as exc:
            raise Mismatch(
                "type", "Не удалось получить численный массив. Проверь тип результата."
            ) from exc
    if actual.shape != expected.shape:
        detail = (
            f"Ожидается {tuple(expected.shape)}, получено {tuple(actual.shape)}."
            if public
            else (
                "Проверь размер результата для других входов, включая единичные оси и пустые выборки."
            )
        )
        raise Mismatch("shape", "Форма не совпала. " + detail)
    tolerance = dict(rtol=1e-5, atol=1e-7)
    if pandas_result:
        if not actual.index.equals(expected.index):
            raise Mismatch("index", "Проверь метки индекса и порядок строк.")
        if isinstance(expected, pd.DataFrame) and not actual.columns.equals(expected.columns):
            raise Mismatch("columns", "Проверь названия и порядок столбцов.")
        assert_equal = (
            pd.testing.assert_frame_equal
            if isinstance(expected, pd.DataFrame)
            else pd.testing.assert_series_equal
        )
        try:
            assert_equal(
                actual,
                expected,
                check_dtype=False,
                check_names=False,
                check_exact=False,
                check_categorical=False,
                **tolerance,
            )
            return
        except AssertionError:
            pass
    elif tensor_result:
        if actual.dtype != expected.dtype:
            raise Mismatch("dtype", "Тип данных тензора отличается от требуемого.")
        a, b = actual.detach().cpu(), expected.detach().cpu()
        if a.is_floating_point() or a.is_complex():
            if torch.allclose(a, b, equal_nan=True, **tolerance):
                return
        elif torch.equal(a, b):
            return
    elif actual.dtype.kind not in "buifc":
        raise Mismatch("type", "Ожидаются числовые значения.")
    elif actual.dtype.kind in "bui" and expected.dtype.kind in "bui":
        if np.array_equal(actual, expected):
            return
    elif np.allclose(actual, expected, equal_nan=True, **tolerance):
        return
    raise Mismatch(
        "values", "Форма совпала, но значения отличаются. Проверь вычисления и порядок элементов."
    )


def describe_error(exc, public):
    frames = traceback.extract_tb(exc.__traceback__)
    line = next((f.lineno for f in reversed(frames) if f.filename == "<solution>"), None)
    if isinstance(exc, SyntaxError):
        line = exc.lineno
    location = f"Строка {line}. " if line else ""
    detail = (exc.msg if isinstance(exc, SyntaxError) else str(exc))[:700] if public else ""
    return location + type(exc).__name__ + (f": {detail}" if detail else "")


def evaluate(request, result, preview, log):
    # -I excludes the user's pip packages on Windows. Add only the package directory,
    # without executing .pth files or adding any other project / current directory.
    user_site = request["user_site"]
    if user_site:
        sys.path.append(user_site)
    check = request["check"]
    check_figure = None
    if check and request["plot"]:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from exercises.figures import check_figure

        sys.path.pop(0)
    setup = {}
    exec(request["setup"], setup)
    head = ast.parse("def " + request["signature"] + ":\n    pass").body[0]
    names = [arg.arg for arg in head.args.args]
    sample = eval(request["cases"][0], setup)
    user = dict(
        setup, **dict(zip(names, sample, strict=True)), display=preview.display, __name__="__main__"
    )
    if check:
        reference = dict(setup)
        exec(request["solution"], reference)

    for i, expression in enumerate(request["cases"]):
        public = i == 0
        label = "Открытый пример. " if public else f"Проверка {i+1}. "
        args = eval(expression, setup)
        log.visible = public
        try:
            if public:
                exec(compile(request["code"], "<solution>", "exec"), user)
            if "solve" not in user and check:
                raise NameError("Определи функцию solve.")
            value = user["solve"](*args) if "solve" in user else None
            if public:
                if value is not None:
                    preview.display(value)
                preview.finish()
        except BaseException as exc:
            result.update(
                status="error",
                error_kind=type(exc).__name__,
                message=label + describe_error(exc, public),
            )
            return
        finally:
            # Suppress reference prints and private-case output, even if a check fails.
            log.visible = False
        if not check:
            result.update(status="ran", message="Пример выполнен без проверки.")
            return
        expected = reference["solve"](*eval(expression, setup))
        try:
            compare(value, expected, public, check_figure)
        except Mismatch as exc:
            result.update(status="failed", error_kind=exc.kind, message=label + str(exc))
            return
        finally:
            plt = sys.modules.get("matplotlib.pyplot")
            if plt:
                plt.close("all")
        result["passed"] += 1
    result.update(status="passed", message="Все проверки пройдены.")


def main():
    request = json.loads(sys.stdin.buffer.read())
    preview, log = Preview(), Log()
    result = dict(
        status="infra",
        passed=0,
        total=len(request["cases"]) if request["check"] else 0,
        outputs=preview.outputs,
        error_kind="",
        message="",
    )
    with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        try:
            evaluate(request, result, preview, log)
        except BaseException as exc:
            reason = (
                f"Отсутствует зависимость {exc.name}."
                if isinstance(exc, ModuleNotFoundError)
                else (f"Ошибка среды проверки ({type(exc).__name__}).")
            )
            result.update(status="infra", error_kind="infra", message=reason)
        result["stdout"] = log.getvalue()
    Path("result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
