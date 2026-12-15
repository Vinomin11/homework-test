"""Преобразование текста на учебном языке в текст JSON."""

import json

from src.evaluator import evaluate
from src.grammar import parse_text

JSON_INDENT = 2


def translate(text):
    """Преобразовать текст программы в JSON.

    Каждое объявление константы становится полем JSON-объекта.

    Raises:
        TranslatorError: при синтаксической ошибке или ошибке вычисления.
    """
    constants = evaluate(parse_text(text))
    return json.dumps(constants, ensure_ascii=False, indent=JSON_INDENT)