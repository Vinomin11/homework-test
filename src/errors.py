"""Исключения приложения."""


class TranslatorError(Exception):
    """Базовая ошибка: её сообщение показывается пользователю."""


class InputFileError(TranslatorError):
    """Входной файл не найден или не читается."""


class ConfigSyntaxError(TranslatorError):
    """Синтаксическая ошибка во входном тексте."""


class EvaluationError(TranslatorError):
    """Ошибка вычисления константы или константного выражения."""