"""Тесты учебного конфигурационного языка: все конструкции и ошибки."""

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from lark.exceptions import LarkError

from src import cli
from src.errors import ConfigError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = {
    "host_port": 8080,
    "timeout": 30,
    "limits": {"connections": 100, "rate_per_second": 150.0},
}
PHYSICS = {
    "mass": 2.5,
    "gravity": 9.81,
    "samples": {"count": 1000, "step": 0.01},
    "damping": -0.004,
}


def example_path(name: str) -> str:
    """Путь к примеру конфигурации из папки examples."""
    return os.path.join(ROOT, "examples", name)


def call(text: str) -> tuple:
    """Запуск cli.run с подменой stdin; возвращает код, stdout, stderr."""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch("sys.stdin", io.StringIO(text)):
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.run()
    return code, out.getvalue(), err.getvalue()


class NumberTest(unittest.TestCase):
    """Числа во всех формах из спецификации."""

    def test_integer(self) -> None:
        """Целые числа, включая отрицательные."""
        self.assertEqual(cli.translate("42"), 42)
        self.assertEqual(cli.translate("-7"), -7)

    def test_float(self) -> None:
        """Дробные с точкой до и после целой части."""
        self.assertEqual(cli.translate("1.5"), 1.5)
        self.assertEqual(cli.translate(".5"), 0.5)
        self.assertEqual(cli.translate("5."), 5.0)

    def test_exponent(self) -> None:
        """Экспонента с плюсом и минусом."""
        self.assertEqual(cli.translate("1e3"), 1000.0)
        self.assertEqual(cli.translate("-2.5E-2"), -0.025)


class CommentTest(unittest.TestCase):
    """Однострочные и многострочные комментарии игнорируются."""

    def test_single_line(self) -> None:
        """Комментарий ! до конца строки."""
        self.assertEqual(cli.translate("! hello\n42"), 42)

    def test_multi_line(self) -> None:
        """Комментарий --[[ ... ]] на несколько строк."""
        self.assertEqual(cli.translate("--[[ a\nb ]] 42"), 42)


class DictTest(unittest.TestCase):
    """Словари, включая пустой и вложенные."""

    def test_empty(self) -> None:
        """Пустой словарь."""
        self.assertEqual(cli.translate("@{ }"), {})

    def test_pairs(self) -> None:
        """Пары имя = значение с точкой с запятой."""
        self.assertEqual(cli.translate("@{ a = 1; b = 2.5; }"),
                         {"a": 1, "b": 2.5})

    def test_nested(self) -> None:
        """Вложенный словарь и комментарий внутри."""
        text = "@{ outer = @{ inner = -3; }; ! note\n }"
        self.assertEqual(cli.translate(text), {"outer": {"inner": -3}})


class ConstantTest(unittest.TestCase):
    """set и ?(имя) на этапе трансляции."""

    def test_lookup(self) -> None:
        """Константа подставляется своим значением."""
        text = "set timeout = 30; @{ t = ?(timeout); }"
        self.assertEqual(cli.translate(text), {"t": 30})

    def test_constant_dict(self) -> None:
        """Константой может быть словарь."""
        text = "set limits = @{ n = 1; }; @{ l = ?(limits); }"
        self.assertEqual(cli.translate(text), {"l": {"n": 1}})

    def test_unknown(self) -> None:
        """Необъявленная константа - ошибка."""
        with self.assertRaises(ConfigError):
            cli.translate("?(missing)")

    def test_forward(self) -> None:
        """Обращение к константе до её объявления - ошибка."""
        text = "set a = ?(late); set late = 2; @{ x = ?(a); }"
        with self.assertRaises(ConfigError):
            cli.translate(text)


class SyntaxErrorTest(unittest.TestCase):
    """Синтаксические ошибки отклоняются парсером lark."""

    def cases(self) -> list:
        """Тексты с нарушениями синтаксиса."""
        return ["@{ a = 1;", "@{ a = 1 }", "@{ A = 1; }", "42 42"]

    def test_syntax(self) -> None:
        """Незакрытый словарь, пропуск ;, имя с заглавной, мусор."""
        for text in self.cases():
            with self.assertRaises(LarkError):
                cli.translate(text)


class CliTest(unittest.TestCase):
    """Командная строка: stdout чистый JSON, ошибки в stderr с кодом 1."""

    def test_success(self) -> None:
        """Успех: код 0, на stdout только JSON."""
        code, out, err = call("set n = 1; @{ a = ?(n); }")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out), {"a": 1})

    def test_failure(self) -> None:
        """Ошибка: код 1, сообщение в stderr, stdout пуст."""
        code, out, err = call("@{ a = ; }")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("error:", err)


class ExampleTest(unittest.TestCase):
    """Два примера конфигураций из разных предметных областей."""

    def test_server(self) -> None:
        """Веб-сервер: порт, таймаут из константы, вложенные пределы."""
        with open(example_path("server.cfg"), encoding="utf-8") as source:
            self.assertEqual(cli.translate(source.read()), SERVER)

    def test_physics(self) -> None:
        """Физический эксперимент: масса, шаг дискретизации, затухание."""
        with open(example_path("physics.cfg"), encoding="utf-8") as source:
            self.assertEqual(cli.translate(source.read()), PHYSICS)


if __name__ == "__main__":
    unittest.main()