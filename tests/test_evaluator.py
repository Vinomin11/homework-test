"""Тесты вычисления констант и константных выражений."""

import unittest

from src.errors import EvaluationError
from src.evaluator import evaluate
from src.grammar import parse_text


def values(text):
    """Разобрать и вычислить программу, вернуть словарь констант."""
    return evaluate(parse_text(text))


def result_of(expression):
    """Вычислить выражение ?[expression] и вернуть его значение."""
    return values(f"A is ?[{expression}];")["A"]


class ConstantTest(unittest.TestCase):
    """Проверки объявлений и использования констант."""

    def test_number_and_array(self):
        """Число и массив сохраняются как есть."""
        result = values("A is 5; B is array(1, array(2));")
        self.assertEqual(result, {"A": 5, "B": [1, [2]]})

    def test_declaration_order_is_kept(self):
        """Порядок объявления сохраняется."""
        result = values("B is 1; A is 2; C is 3;")
        self.assertEqual(list(result), ["B", "A", "C"])

    def test_constant_in_expression(self):
        """Константу можно использовать в выражении."""
        self.assertEqual(values("A is 5; B is ?[A 1 +];")["B"], 6)

    def test_chain_of_constants(self):
        """Константы могут зависеть друг от друга по цепочке."""
        result = values("A is 1; B is ?[A 1 +]; C is ?[B 1 +];")
        self.assertEqual(result["C"], 3)

    def test_single_name(self):
        """Выражение из одного имени возвращает значение константы."""
        self.assertEqual(values("A is 7; B is ?[A];")["B"], 7)

    def test_undefined_constant(self):
        """Использование необъявленной константы — ошибка."""
        with self.assertRaises(EvaluationError):
            values("A is ?[B 1 +];")

    def test_use_before_declaration(self):
        """Константу нельзя использовать раньше объявления."""
        with self.assertRaises(EvaluationError):
            values("A is ?[B]; B is 1;")

    def test_redeclaration(self):
        """Повторное объявление константы — ошибка."""
        with self.assertRaises(EvaluationError) as context:
            values("A is 1;\nA is 2;")
        self.assertIn("строка 2", str(context.exception))


class OperationTest(unittest.TestCase):
    """Проверки операций + - * / в постфиксной форме."""

    def test_addition(self):
        """Сложение."""
        self.assertEqual(result_of("2 3 +"), 5)

    def test_subtraction(self):
        """Вычитание: порядок операндов важен."""
        self.assertEqual(result_of("3 10 -"), -7)

    def test_multiplication(self):
        """Умножение."""
        self.assertEqual(result_of("4 -5 *"), -20)

    def test_division_exact(self):
        """Деление нацело даёт целое число."""
        self.assertEqual(result_of("6 3 /"), 2)

    def test_division_fraction(self):
        """Деление с остатком даёт дробное число."""
        self.assertEqual(result_of("7 2 /"), 3.5)

    def test_postfix_priority(self):
        """Порядок вычислений задаётся постфиксной записью."""
        self.assertEqual(result_of("2 3 4 * +"), 14)
        self.assertEqual(result_of("2 3 + 4 *"), 20)

    def test_fraction_becomes_integer(self):
        """Результат вида 7.0 превращается в 7."""
        self.assertEqual(result_of("7 2 / 2 *"), 7)
        self.assertIsInstance(result_of("7 2 / 2 *"), int)

    def test_nested_expressions(self):
        """Вложенные выражения вычисляются изнутри наружу."""
        self.assertEqual(result_of("?[1 2 +] ?[3 4 *] +"), 15)

    def test_division_by_zero(self):
        """Деление на ноль — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("1 0 /")

    def test_not_enough_operands(self):
        """Операции не хватает операндов — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("1 +")

    def test_extra_values(self):
        """Лишние значения в стеке — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("1 2")

    def test_operation_on_array(self):
        """Арифметика над массивом — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("array(1) 2 +")


class SortTest(unittest.TestCase):
    """Проверки функции sort()."""

    def test_sort_literal(self):
        """Сортировка массива-литерала по возрастанию."""
        self.assertEqual(result_of("array(3, 1, 2) sort"), [1, 2, 3])

    def test_sort_constant(self):
        """Сортировка массива, лежащего в константе."""
        result = values("A is array(5, -1, 3); B is ?[A sort];")
        self.assertEqual(result["B"], [-1, 3, 5])
        self.assertEqual(result["A"], [5, -1, 3])

    def test_sort_duplicates_and_empty(self):
        """Повторы сохраняются, пустой массив остаётся пустым."""
        self.assertEqual(result_of("array(2, 1, 2) sort"), [1, 2, 2])
        self.assertEqual(result_of("array() sort"), [])

    def test_sort_computed_array(self):
        """Сортировка массива с вычисляемыми элементами."""
        expression = "array(?[2 3 *], ?[1 1 +]) sort"
        self.assertEqual(result_of(expression), [2, 6])

    def test_sort_then_sort(self):
        """Повторная сортировка отсортированного."""
        self.assertEqual(result_of("array(2, 1) sort sort"), [1, 2])

    def test_sort_number_is_error(self):
        """sort() от числа — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("5 sort")

    def test_sort_nested_arrays_is_error(self):
        """sort() от массива массивов — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("array(array(1)) sort")

    def test_sort_without_operand(self):
        """sort() без операнда — ошибка."""
        with self.assertRaises(EvaluationError):
            result_of("sort")


class ErrorLineTest(unittest.TestCase):
    """Ошибки вычисления указывают номер строки."""

    def test_line_number(self):
        """Номер строки объявления попадает в сообщение."""
        with self.assertRaises(EvaluationError) as context:
            values("A is 1;\n\nB is ?[A 0 /];")
        self.assertIn("строка 3", str(context.exception))


if __name__ == "__main__":
    unittest.main()