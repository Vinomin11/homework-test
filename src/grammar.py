"""Грамматика учебного конфигурационного языка (на базе pyparsing).

Синтаксис:

    =begin
    многострочный комментарий
    =end
    ИМЯ is значение;
    значение: число | array( значение, ... ) | ?[ выражение ]
    выражение (постфиксная форма): значения, имена и операции + - * / sort
"""

import pyparsing as pp

from src.ast_nodes import (
    Array,
    ConstExpr,
    Declaration,
    Name,
    Number,
    Operator,
)
from src.errors import ConfigSyntaxError

COMMENT_PATTERN = r"=begin[\s\S]*?=end"
NUMBER_PATTERN = r"[+-]?\d+(?![\w.])"
NAME_PATTERN = r"[A-Z]+(?!\w)"
OPERATOR_PATTERN = r"[-+*/]"
SORT_WORD = "sort"
ARRAY_WORD = "array"
DECLARE_WORD = "is"
COMMENT_START = "=begin"
COMMENT_END = "=end"
NOT_FOUND = -1
ENGLISH_EXPECTED = "Expected"
RUSSIAN_EXPECTED = "ожидалось"


def make_number(tokens):
    """Создать узел Number из найденного числа."""
    return Number(int(tokens[0]))


def make_name(tokens):
    """Создать узел Name из найденного имени."""
    return Name(tokens[0])


def make_operator(tokens):
    """Создать узел Operator из найденной операции."""
    return Operator(tokens[0])


def make_array(tokens):
    """Создать узел Array из найденных элементов."""
    return Array(list(tokens))


def make_expression(tokens):
    """Создать узел ConstExpr из найденных элементов выражения."""
    return ConstExpr(list(tokens))


def make_declaration(source, location, tokens):
    """Создать узел Declaration и запомнить номер его строки."""
    line = pp.lineno(location, source)
    return Declaration(tokens[0].name, tokens[1], line)


def build_grammar():
    """Собрать грамматику языка и вернуть выражение pyparsing."""
    number = pp.Regex(NUMBER_PATTERN).set_name("целое число")
    number.set_parse_action(make_number)
    name = pp.Regex(NAME_PATTERN).set_name("имя из заглавных букв")
    name.set_parse_action(make_name)
    operator = pp.Regex(OPERATOR_PATTERN) | pp.Keyword(SORT_WORD)
    operator = operator.set_name("операция")
    operator.set_parse_action(make_operator)

    value = pp.Forward().set_name("значение")
    items = pp.Opt(value + pp.ZeroOrMore(pp.Suppress(",") + value))
    array = pp.Keyword(ARRAY_WORD).suppress() - pp.Suppress("(")
    array = (array - items - pp.Suppress(")")).set_parse_action(make_array)
    array.set_name("массив")
    element = (value | name | operator).set_name("элемент выражения")
    expression = pp.Suppress("?[") - pp.OneOrMore(element) - pp.Suppress("]")
    expression.set_name("константное выражение")
    expression.set_parse_action(make_expression)
    value <<= (number | array | expression).set_name("значение")

    declare = pp.Keyword(DECLARE_WORD).set_name(f"'{DECLARE_WORD}'")
    declaration = name - declare.suppress() - value
    declaration = (declaration - pp.Suppress(";"))
    declaration.set_parse_action(make_declaration)
    end = pp.StringEnd().set_name("объявление константы или конец файла")
    grammar = pp.ZeroOrMore(declaration) + end
    grammar.ignore(pp.Regex(COMMENT_PATTERN))
    return grammar


GRAMMAR = build_grammar()


def check_comments(text):
    """Проверить, что каждый комментарий =begin закрыт строкой =end.

    Raises:
        ConfigSyntaxError: если найден незакрытый комментарий.
    """
    position = 0
    while True:
        start = text.find(COMMENT_START, position)
        if start == NOT_FOUND:
            return
        end = text.find(COMMENT_END, start + len(COMMENT_START))
        if end == NOT_FOUND:
            line = text.count("\n", 0, start) + 1
            raise ConfigSyntaxError(
                f"синтаксическая ошибка (строка {line}): "
                f"комментарий {COMMENT_START} не закрыт {COMMENT_END}"
            )
        position = end + len(COMMENT_END)


def parse_text(text):
    """Разобрать текст программы.

    Returns:
        Список узлов Declaration в порядке следования в тексте.

    Raises:
        ConfigSyntaxError: если текст не соответствует грамматике.
    """
    check_comments(text)
    try:
        result = GRAMMAR.parse_string(text, parse_all=True)
    except pp.ParseBaseException as error:
        message = error.msg.replace(ENGLISH_EXPECTED, RUSSIAN_EXPECTED, 1)
        raise ConfigSyntaxError(
            f"синтаксическая ошибка (строка {error.lineno}, "
            f"столбец {error.col}): {message}"
        ) from error
    return list(result)