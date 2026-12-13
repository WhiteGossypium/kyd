"""Построение объектов Python из дерева разбора с подстановкой констант."""

from typing import Any, Dict, List, Tuple

from lark import Token, Transformer

from src.errors import ConfigError


def number_value(text: str) -> Any:
    """Число из текста: int без точки и экспоненты, иначе float."""
    return float(text) if any(ch in text for ch in ".eE") else int(text)


class Translator(Transformer):
    """Дерево разбора lark в объекты Python; константы подставляются сразу."""

    def __init__(self) -> None:
        """Пустая таблица констант этапа трансляции."""
        super().__init__()
        self.constants: Dict[str, Any] = {}

    def start(self, items: List[Any]) -> Any:
        """Значение конфигурации - последний элемент списка."""
        return items[-1]

    def decl(self, items: List[Any]) -> None:
        """Объявление set: запоминаем константу для этапа трансляции."""
        name, value = items
        self.constants[str(name)] = value
        return None

    def pair(self, items: List[Any]) -> Tuple[str, Any]:
        """Пара имя-значение для словаря."""
        name, value = items
        return str(name), value

    def dict(self, items: List[Any]) -> Dict[str, Any]:
        """Словарь из списка пар."""
        return dict(items)

    def value(self, items: List[Any]) -> Any:
        """Значение: токен NUMBER становится числом, остальное как есть."""
        item = items[0]
        if isinstance(item, Token):
            return number_value(str(item))
        return item

    def lookup(self, items: List[Any]) -> Any:
        """Вычисление ?(имя): значение константы, объявленной ранее."""
        name = str(items[0])
        if name not in self.constants:
            raise ConfigError(
                f"unknown constant '{name}': declare it with set earlier"
            )
        return self.constants[name]