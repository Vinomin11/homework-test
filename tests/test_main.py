"""Тесты командной строки: чтение файла, вывод JSON, ошибки."""

import contextlib
import io
import json
import os
import tempfile
import unittest

from src.main import EXIT_ERROR, EXIT_OK, main

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")


def run_cli(args):
    """Запустить main и вернуть (код, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    """Проверки работы приложения с файлами."""

    def write_file(self, text, encoding="utf-8"):
        """Записать текст во временный файл и вернуть путь к нему."""
        handle, path = tempfile.mkstemp(suffix=".cfg")
        with os.fdopen(handle, "w", encoding=encoding) as file:
            file.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_json_goes_to_stdout(self):
        """Результат выводится в стандартный вывод."""
        path = self.write_file("A is ?[1 2 +];")
        code, out, err = run_cli(["--input", path])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(json.loads(out), {"A": 3})
        self.assertEqual(err, "")

    def test_short_option(self):
        """Работает короткая форма -i."""
        path = self.write_file("A is 1;")
        code, out, _ = run_cli(["-i", path])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(json.loads(out), {"A": 1})

    def test_example_files(self):
        """Файлы из папки examples переводятся без ошибок."""
        for name in ("web_server.cfg", "school.cfg"):
            code, out, _ = run_cli(["-i", os.path.join(EXAMPLES, name)])
            self.assertEqual(code, EXIT_OK)
            self.assertIsInstance(json.loads(out), dict)

    def test_file_with_bom_and_cyrillic_comment(self):
        """Файл с BOM и русским комментарием читается."""
        path = self.write_file("=begin\nкомментарий\n=end\nA is 1;",
                               encoding="utf-8-sig")
        code, out, _ = run_cli(["-i", path])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(json.loads(out), {"A": 1})

    def test_syntax_error(self):
        """Синтаксическая ошибка: сообщение в stderr, пустой stdout."""
        path = self.write_file("A is 1")
        code, out, err = run_cli(["-i", path])
        self.assertEqual(code, EXIT_ERROR)
        self.assertEqual(out, "")
        self.assertIn("Ошибка: синтаксическая ошибка", err)

    def test_evaluation_error(self):
        """Ошибка вычисления: сообщение в stderr."""
        path = self.write_file("A is ?[1 0 /];")
        code, _, err = run_cli(["-i", path])
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("деление на ноль", err)

    def test_missing_file(self):
        """Несуществующий файл: понятное сообщение."""
        code, _, err = run_cli(["-i", "no_such_file.cfg"])
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("не удалось прочитать файл", err)

    def test_missing_option(self):
        """Без --input argparse завершает работу с кодом 2."""
        with self.assertRaises(SystemExit) as context:
            run_cli([])
        self.assertEqual(context.exception.code, 2)


if __name__ == "__main__":
    unittest.main()