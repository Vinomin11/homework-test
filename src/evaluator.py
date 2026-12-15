"""Вычисление констант и константных выражений (постфиксная форма)."""

import operator

from src.ast_nodes import Array, Name, Number, Operator
from src.errors import EvaluationError

SORT_WORD = "sort"
BINARY_ARITY = 2
UNARY_ARITY = 1
SINGLE_RESULT = 1


def is_number(value):
    """Проверить, что значение — число (а не массив)."""
    return isinstance(value, (int, float))


def divide(left, right):
    """Разделить left на right: целое, если делится нацело."""
    if not right:
        raise EvaluationError("деление на ноль")
    if isinstance(left, int) and isinstance(right, int) and not left % right:
        return left // right
    return left / right


BINARY_OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": divide,
}


def normalize(number):
    """Превратить число вида 7.0 в целое 7."""
    if isinstance(number, float) and number.is_integer():
        return int(number)
    return number


def apply_binary(symbol, stack):
    """Применить бинарную операцию к двум верхним элементам стека."""
    if len(stack) < BINARY_ARITY:
        raise EvaluationError(f"для операции '{symbol}' не хватает операндов")
    right = stack.pop()
    left = stack.pop()
    if not (is_number(left) and is_number(right)):
        raise EvaluationError(f"операция '{symbol}' применяется к числам")
    stack.append(normalize(BINARY_OPERATIONS[symbol](left, right)))


def apply_sort(stack):
    """Заменить верхний элемент стека (массив чисел) отсортированным."""
    if len(stack) < UNARY_ARITY:
        raise EvaluationError("для sort() не хватает операнда")
    array = stack.pop()
    if not isinstance(array, list) or not all(map(is_number, array)):
        raise EvaluationError("sort() применяется к массиву чисел")
    stack.append(sorted(array))


def apply_operator(symbol, stack):
    """Выполнить операцию или функцию над стеком."""
    if symbol == SORT_WORD:
        apply_sort(stack)
    else:
        apply_binary(symbol, stack)


def lookup_constant(name, constants):
    """Найти значение константы по имени."""
    if name not in constants:
        raise EvaluationError(f"константа {name} не объявлена")
    return constants[name]


def evaluate_expression(elements, constants):
    """Вычислить постфиксное выражение с помощью стека.

    Числа, массивы и имена кладутся в стек, операция берёт операнды
    из стека и кладёт обратно результат. В конце в стеке должно
    остаться ровно одно значение.
    """
    stack = []
    for element in elements:
        if isinstance(element, Operator):
            apply_operator(element.symbol, stack)
        else:
            stack.append(evaluate_value(element, constants))
    if len(stack) != SINGLE_RESULT:
        raise EvaluationError(
            "в выражении должно остаться ровно одно значение, "
            f"а осталось {len(stack)}"
        )
    return stack[0]


def evaluate_value(node, constants):
    """Вычислить узел дерева и вернуть обычное значение Python."""
    if isinstance(node, Number):
        return node.value
    if isinstance(node, Array):
        return [evaluate_value(item, constants) for item in node.items]
    if isinstance(node, Name):
        return lookup_constant(node.name, constants)
    return evaluate_expression(node.elements, constants)


def evaluate_declaration(declaration, constants):
    """Вычислить значение объявления; ошибки дополняются номером строки."""
    if declaration.name in constants:
        raise EvaluationError(
            f"строка {declaration.line}: "
            f"константа {declaration.name} уже объявлена"
        )
    try:
        return evaluate_value(declaration.value, constants)
    except EvaluationError as error:
        raise EvaluationError(
            f"строка {declaration.line}: {error}"
        ) from error


def evaluate(declarations):
    """Вычислить все объявления по порядку.

    Returns:
        Словарь {имя константы: значение} в порядке объявления.
    """
    constants = {}
    for declaration in declarations:
        constants[declaration.name] = evaluate_declaration(
            declaration, constants
        )
    return constants