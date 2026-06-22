from __future__ import annotations
from typing import Dict, Optional, Union

from .operator import Operator

class Node:
    # Убрана конфликтующая аннотация get_value
    operands: Dict[str, "Node"]
    __n_value: Union[str, Operator]

    def __init__(
        self,
        n_value: Union[str, Operator],
        operands: Optional[Dict[str, "Node"]] = None,
    ):
        self.__n_value = n_value
        # Гарантируем, что у каждой ноды свой изолированный словарь
        self.operands = dict(operands) if operands is not None else {}

        if isinstance(n_value, Operator):
            # Безопасное получение ожидаемых операндов
            expected = getattr(n_value, "operands", [])

            missing = set(expected) - self.operands.keys()
            extra = self.operands.keys() - set(expected)

            if missing or extra:
                raise ValueError(
                    f"Operands mismatch for '{n_value}': "
                    f"missing={missing}, extra={extra}"
                )

    def is_operator(self) -> bool:
        return isinstance(self.__n_value, Operator)

    def is_value(self) -> bool:
        return isinstance(self.__n_value, str)

    def get_operator(self) -> Optional[Operator]:
        return self.__n_value if self.is_operator() else None

    def get_value(self) -> Optional[str]:
        return self.__n_value if self.is_value() else None

    def set_child(self, name: str, node: "Node"):
        self.operands[name] = node

    def get(self, name: str) -> Optional["Node"]:
        return self.operands.get(name)

    def copy(self) -> "Node":
        # Глубокое копирование структуры дерева для защиты от side-эффектов в Solver
        return Node(
            self.__n_value,
            {k: v.copy() for k, v in self.operands.items()}
        )

    # ====================================================================
    # ДОБАВЛЕНО: Инфиксный принтер (Перевод дерева AST обратно в математику)
    # ====================================================================
    def to_expr_string(self) -> str:
        """Рекурсивно собирает AST-дерево в чистую математическую строку"""
        if self.is_value():
            return str(self.get_value())

        operator_obj = self.get_operator()
        op_name = operator_obj.op_name if operator_obj else "unknown"

        # Имена стандартных унарных функций
        trig_and_funcs = ("sqrt", "sin", "cos", "tg", "ctg", "ln", "lg", "abs")

        # Если это функция (аргумент лежит в 'value', 'left' или 'right')
        if op_name in trig_and_funcs:
            arg = self.get("value") or self.get("left") or self.get("right")
            arg_str = arg.to_expr_string() if arg else ""
            return f"{op_name}({arg_str})"

        # Если это классический логарифм log_a(b)
        if op_name == "log":
            base = self.get("base") or self.get("left")
            argument = self.get("argument") or self.get("right")
            base_str = base.to_expr_string() if base else "e"
            arg_str = argument.to_expr_string() if argument else ""
            return f"log_{base_str}({arg_str})"

        # Если это бинарный оператор (+, -, *, /, ^, =)
        left = self.get("left")
        right = self.get("right")

        left_str = left.to_expr_string() if left else ""
        right_str = right.to_expr_string() if right else ""

        # Собираем инфиксную запись выражения
        return f"{left_str} {op_name} {right_str}".strip()

    def __repr__(self) -> str:
        # Для разработчика в консоли оставляем структурное дерево
        return self.__repr_tree()

    def __str__(self) -> str:
        # ИСПРАВЛЕНО: Для внешнего мира и Солвера теперь отдаем ЧИСТУЮ математику ("10 + 2" или "12")
        return self.to_expr_string()

    def __repr_tree(self, indent: int = 0) -> str:
        pad = "  " * indent
        # Выводим имя оператора, если это Operator object
        val_to_print = self.__n_value.op_name if isinstance(self.__n_value, Operator) else self.__n_value

        if not self.operands:
            return f"{pad}Node({val_to_print})"

        lines = [f"{pad}Node({val_to_print})"]
        for name, node in self.operands.items():
            lines.append(f"{pad}  {name}:")
            # Безопасный вызов приватного метода визуализации структуры
            lines.append(node._Node__repr_tree(indent + 2))

        return "\n".join(lines)

    def to_dict(self) -> dict:
        """Рекурсивно конвертирует дерево AST в JSON-совместимый словарь"""
        # Определяем понятный тип ноды
        node_type = "operator" if self.is_operator() else "value"
        
        # Получаем строковое представление значения/оператора
        operator_obj = self.get_operator()
        name = operator_obj.op_name if operator_obj else self.get_value()

        result = {
            "type": node_type,
            "name": name,
        }

        # Если это оператор, рекурсивно собираем его операнды
        if self.operands:
            result["operands"] = {
                name: child.to_dict() for name, child in self.operands.items()
            }

        return result

    def is_constant_subtree(self) -> bool:
        """
        Рекурсивно проверяет, состоит ли поддерево только из чисел и операторов/функций.
        Если натыкается на переменную (строку, которая не является числом), возвращает False.
        """
        # 1. Если это листовой узел (просто значение, без операндов)
        if self.is_value():
            val = self.get_value()
            if val is None:
                return False
            
            # Проверяем, является ли строка числом (целым или с плавающей точкой)
            # Учитываем возможный минус перед числом
            clean_val = val.replace(" ", "")
            if clean_val.startswith("-"):
                clean_val = clean_val[1:]
                
            # Если это чистые цифры или число с точкой (например, "3.14")
            if clean_val.isdigit() or clean_val.replace(".", "", 1).isdigit():
                return True
                
            # Если это не число (значит, переменная: 'x', 'a', 'y' и т.д.)
            return False

        # 2. Если это оператор или функция (узел с операндами)
        # Мы рекурсивно проверяем абсолютно все его операнды, сколько бы их ни было
        for child_node in self.operands.values():
            if not child_node.is_constant_subtree():
                return False

        return True