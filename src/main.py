"""Точка входа: python -m src.main --input файл."""

import argparse
import sys
from pathlib import Path

from src.errors import InputFileError, TranslatorError
from src.translator import translate

EXIT_OK = 0
EXIT_ERROR = 1


def build_parser():
    """Создать разборщик параметров командной строки."""
    parser = argparse.ArgumentParser(
        description="Перевод учебного конфигурационного языка в JSON."
    )
    parser.add_argument(
        "--input", "-i", required=True,
        help="путь к входному файлу на учебном языке",
    )
    return parser


def read_input(path):
    """Прочитать входной файл (UTF-8, допускается BOM)."""
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise InputFileError(
            f"не удалось прочитать файл {path}: {error}"
        ) from error


def main(argv=None):
    """Запустить приложение: JSON выводится в стандартный вывод."""
    args = build_parser().parse_args(argv)
    try:
        print(translate(read_input(args.input)))
    except TranslatorError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())