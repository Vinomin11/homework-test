"""Узлы синтаксического дерева учебного конфигурационного языка."""

from dataclasses import dataclass


@dataclass
class Number:
    """Целое число."""

    value: int


@dataclass
class Name:
    """Имя константы (встречается внутри константного выражения)."""

    name: str


@dataclass
class Operator:
    """Операция или функция константного выражения: + - * / sort."""

    symbol: str


@dataclass
class Array:
    """Массив: array( значение, значение, ... )."""

    items: list


@dataclass
class ConstExpr:
    """Константное выражение в постфиксной форме: ?[имя 1 +]."""

    elements: list


@dataclass
class Declaration:
    """Объявление константы: ИМЯ is значение;"""

    name: str
    value: object
    line: int