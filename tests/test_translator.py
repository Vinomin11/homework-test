"""Тесты перевода в JSON и примеров конфигураций."""

import json
import os
import unittest

from src.errors import TranslatorError
from src.translator import translate

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")


def read_example(name):
    """Прочитать файл из папки examples."""
    path = os.path.join(EXAMPLES, name)
    with open(path, encoding="utf-8") as file:
        return file.read()


class TranslateTest(unittest.TestCase):
    """Проверки формата вывода."""

    def test_valid_json(self):
        """Результат — корректный JSON-объект."""
        result = json.loads(translate("A is 1; B is array(1, 2);"))
        self.assertEqual(result, {"A": 1, "B": [1, 2]})

    def test_empty_program(self):
        """Пустая программа даёт пустой объект."""
        self.assertEqual(json.loads(translate("")), {})

    def test_syntax_error_is_translator_error(self):
        """Синтаксическая ошибка наследует TranslatorError."""
        with self.assertRaises(TranslatorError):
            translate("A is ;")

    def test_evaluation_error_is_translator_error(self):
        """Ошибка вычисления наследует TranslatorError."""
        with self.assertRaises(TranslatorError):
            translate("A is ?[1 0 /];")


class ExampleTest(unittest.TestCase):
    """Два примера конфигураций из разных предметных областей."""

    def test_web_server(self):
        """Пример 1: конфигурация веб-сервера."""
        result = json.loads(translate(read_example("web_server.cfg")))
        self.assertEqual(result["WORKERS"], 8)
        self.assertEqual(result["PERWORKER"], 512)
        self.assertEqual(result["TIMEOUTS"], [30, 5, 10, 80])
        self.assertEqual(result["SORTEDTIMEOUTS"], [5, 10, 30, 80])

    def test_school(self):
        """Пример 2: учебная группа."""
        result = json.loads(translate(read_example("school.cfg")))
        self.assertEqual(result["FAILED"], 4)
        self.assertEqual(result["RANKING"], [64, 70, 78, 85, 91])
        self.assertEqual(result["BEST"], [96, 90])
        self.assertEqual(result["OFFSET"], -10)


if __name__ == "__main__":
    unittest.main()