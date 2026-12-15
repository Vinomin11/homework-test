"""Тесты синтаксического разбора учебного конфигурационного языка."""

import unittest

from src.ast_nodes import (
    Array,
    ConstExpr,
    Declaration,
    Name,
    Number,
    Operator,
)
from src.errors import ConfigSyntaxError
from src.grammar import parse_text


def parse_value(text):
    """Разобрать значение одного объявления 'A is <text>;'."""
    return parse_text(f"A is {text};")[0].value


class NumberTest(unittest.TestCase):
    """Проверки чисел [+-]?\\d+."""

    def test_plain(self):
        """Число без знака."""
        self.assertEqual(parse_value("42"), Number(42))

    def test_zero(self):
        """Ноль."""
        self.assertEqual(parse_value("0"), Number(0))

    def test_signs(self):
        """Числа со знаком плюс и минус."""
        self.assertEqual(parse_value("+7"), Number(7))
        self.assertEqual(parse_value("-7"), Number(-7))

    def test_fraction_is_error(self):
        """Дробное число не входит в язык."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("1.5")

    def test_number_with_letters_is_error(self):
        """Число, склеенное с буквами, отклоняется."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("12ab")


class ArrayTest(unittest.TestCase):
    """Проверки массивов array( значение, ... )."""

    def test_empty(self):
        """Пустой массив."""
        self.assertEqual(parse_value("array()"), Array([]))

    def test_one_item(self):
        """Массив из одного элемента."""
        self.assertEqual(parse_value("array(1)"), Array([Number(1)]))

    def test_many_items_and_spaces(self):
        """Несколько элементов, пробелы и переводы строк не важны."""
        value = parse_value("array( 1 ,\n 2,3 )")
        self.assertEqual(value, Array([Number(1), Number(2), Number(3)]))

    def test_nested(self):
        """Массив внутри массива."""
        value = parse_value("array(array(1), array())")
        self.assertEqual(value, Array([Array([Number(1)]), Array([])]))

    def test_expression_inside(self):
        """Константное выражение как элемент массива."""
        value = parse_value("array(?[1 2 +])")
        expected = ConstExpr([Number(1), Number(2), Operator("+")])
        self.assertEqual(value, Array([expected]))

    def test_trailing_comma_is_error(self):
        """Запятая без следующего значения недопустима."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("array(1,)")

    def test_missing_comma_is_error(self):
        """Элементы без запятой недопустимы."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("array(1 2)")

    def test_unclosed_is_error(self):
        """Незакрытый массив недопустим."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("array(1, 2")


class DeclarationTest(unittest.TestCase):
    """Проверки объявлений констант 'ИМЯ is значение;'."""

    def test_declaration(self):
        """Одно объявление, запоминается номер строки."""
        result = parse_text("\n\nAB is 5;")
        self.assertEqual(result, [Declaration("AB", Number(5), 3)])

    def test_several(self):
        """Несколько объявлений идут по порядку."""
        names = [d.name for d in parse_text("A is 1; B is 2;\nC is 3;")]
        self.assertEqual(names, ["A", "B", "C"])

    def test_empty_text(self):
        """Пустой текст — ноль объявлений."""
        self.assertEqual(parse_text(""), [])

    def test_lowercase_name_is_error(self):
        """Имя строчными буквами недопустимо."""
        with self.assertRaises(ConfigSyntaxError):
            parse_text("a is 1;")

    def test_digit_in_name_is_error(self):
        """Цифра в имени недопустима."""
        with self.assertRaises(ConfigSyntaxError):
            parse_text("A1 is 1;")

    def test_missing_semicolon_is_error(self):
        """Без точки с запятой объявление недопустимо."""
        with self.assertRaises(ConfigSyntaxError):
            parse_text("A is 1")

    def test_missing_is_is_error(self):
        """Без слова is объявление недопустимо."""
        with self.assertRaises(ConfigSyntaxError):
            parse_text("A = 1;")

    def test_error_has_position(self):
        """Сообщение об ошибке содержит строку и столбец."""
        with self.assertRaises(ConfigSyntaxError) as context:
            parse_text("A is 1;\nB is ;")
        self.assertIn("строка 2", str(context.exception))
        self.assertIn("столбец", str(context.exception))


class ExpressionTest(unittest.TestCase):
    """Проверки константных выражений ?[ ... ] в постфиксной форме."""

    def test_elements(self):
        """Имя, число и операция разбираются в свои узлы."""
        value = parse_value("?[B 1 +]")
        expected = [Name("B"), Number(1), Operator("+")]
        self.assertEqual(value, ConstExpr(expected))

    def test_all_operations(self):
        """Операции + - * / и sort."""
        value = parse_value("?[+ - * / sort]")
        symbols = [element.symbol for element in value.elements]
        self.assertEqual(symbols, ["+", "-", "*", "/", "sort"])

    def test_signed_number_and_minus(self):
        """-1 — число, а одиночный - — операция."""
        value = parse_value("?[-1 2 -]")
        expected = [Number(-1), Number(2), Operator("-")]
        self.assertEqual(value, ConstExpr(expected))

    def test_nested_expression(self):
        """Выражение внутри выражения."""
        value = parse_value("?[?[1 2 +] 3 *]")
        inner = ConstExpr([Number(1), Number(2), Operator("+")])
        self.assertEqual(
            value, ConstExpr([inner, Number(3), Operator("*")])
        )

    def test_array_operand(self):
        """Массив как операнд выражения."""
        value = parse_value("?[array(2, 1) sort]")
        self.assertEqual(
            value,
            ConstExpr([Array([Number(2), Number(1)]), Operator("sort")]),
        )

    def test_empty_expression_is_error(self):
        """Пустое выражение недопустимо."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("?[]")

    def test_unknown_word_is_error(self):
        """Неизвестная функция недопустима."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("?[A reverse]")

    def test_unclosed_is_error(self):
        """Незакрытое выражение недопустимо."""
        with self.assertRaises(ConfigSyntaxError):
            parse_value("?[1 2 +")


class CommentTest(unittest.TestCase):
    """Проверки многострочных комментариев =begin ... =end."""

    def test_comment_at_start(self):
        """Комментарий в начале файла игнорируется."""
        result = parse_text("=begin\nтекст\nещё строка\n=end\nA is 1;")
        self.assertEqual(result[0].name, "A")

    def test_comment_between_declarations(self):
        """Комментарии между объявлениями; номера строк сохраняются."""
        text = "A is 1;\n=begin\nx\n=end\nB is 2;"
        result = parse_text(text)
        self.assertEqual([d.line for d in result], [1, 5])

    def test_comment_inside_array(self):
        """Комментарий внутри массива."""
        value = parse_value("array(1, =begin 2 =end 3)")
        self.assertEqual(value, Array([Number(1), Number(3)]))

    def test_comment_inside_expression(self):
        """Комментарий внутри константного выражения."""
        value = parse_value("?[1 =begin + =end 2 +]")
        expected = [Number(1), Number(2), Operator("+")]
        self.assertEqual(value, ConstExpr(expected))

    def test_only_comment(self):
        """Файл из одного комментария."""
        self.assertEqual(parse_text("=begin\nA is 1;\n=end"), [])

    def test_unclosed_comment_is_error(self):
        """Комментарий без =end недопустим."""
        with self.assertRaises(ConfigSyntaxError) as context:
            parse_text("A is 1;\n=begin\nтекст")
        self.assertIn("строка 2", str(context.exception))

    def test_single_line_comment_is_not_supported(self):
        """Однострочных комментариев в языке нет."""
        with self.assertRaises(ConfigSyntaxError):
            parse_text("# комментарий\nA is 1;")


if __name__ == "__main__":
    unittest.main()