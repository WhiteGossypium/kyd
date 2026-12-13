"""Транслятор учебного конфигурационного языка: stdin в JSON на stdout."""

import json
import sys
from typing import Any

from lark import Lark
from lark.exceptions import LarkError, VisitError

from src.errors import ConfigError
from src.grammar import GRAMMAR
from src.translator import Translator

FAILURE = 1


def unwrap(error: VisitError) -> Exception:
    """Исходная ошибка пользователя из обёртки lark VisitError."""
    original = error.orig_exc
    return original if isinstance(original, ConfigError) else error


def translate(text: str) -> Any:
    """Разбирает текст конфигурации и возвращает объект Python."""
    tree = Lark(GRAMMAR, parser="lalr").parse(text)
    try:
        return Translator().transform(tree)
    except VisitError as error:
        raise unwrap(error) from None


def run() -> int:
    """Читает stdin, печатает JSON на stdout; ошибки - в stderr с кодом 1."""
    try:
        result = translate(sys.stdin.read())
    except (LarkError, ConfigError) as error:
        print(f"error: {error}", file=sys.stderr)
        return FAILURE
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


def main() -> None:
    """Точка входа командной строки."""
    sys.exit(run())


if __name__ == "__main__":
    main()