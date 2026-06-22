from __future__ import annotations
from typing import Optional, Tuple, List

from .classes.node import Node
from .classes.operator import Associativity
from .token_operator_registy import registry

class Parser:
    """
    Parsing List[Token] for build tree
    """

    root_node: Node = None
    __tokens: List["Token"]

    def __init__(self, tokens: List["Token"]):
        self.__tokens = tokens
        self.root_node = self.__parse(tokens)

    def __parse(self, tokens: List[Token]) -> Node:
        tokens = self.__strip_outer_parentheses(tokens)

        if len(tokens) == 1:
            return Node(tokens[0].t_name)

        return self.__build_node(tokens)

    def __strip_outer_parentheses(self, tokens: List["Token"]) -> List["Token"]:
        """
        Удалить внешние скобки
        """
        while (len(tokens) >= 2) and (tokens[0].t_name == "(") and (tokens[-1].t_name == ")"):
            depth = 0
            valid = True

            for i, token in enumerate(tokens):
                if token.t_name == "(":
                    depth += 1
                elif token.t_name == ")":
                    depth -= 1

                if depth == 0 and i != len(tokens) - 1:
                    valid = False
                    break

            if valid:
                tokens = tokens[1:-1]
            else:
                break

        return tokens

    def __find_operator(self, tokens: List["Token"]) -> Tuple[Optional["Operator"], Optional[int]]:
        """
        Найти подходящий оператор на текущем уровне с корректным учётом ассоциативности.
        """
        # Шаг 1: Ищем бинарные операторы (у них самый низкий приоритет, они должны быть корнем)
        for operators in registry.operator_by_priority:
            
            # ВАЖНО: Ассоциативность у всей группы приоритета (например, + и -) одинаковая.
            # Смотрим на первый оператор в группе, чтобы определить направление обхода.
            if operators and operators[0].associativity == Associativity.LEFT:
                indices = range(len(tokens) - 1, -1, -1)  # Справа налево для LEFT
            else:
                indices = range(len(tokens))              # Слева направо для RIGHT

            depth = 0
            
            # Сначала бежим по токенам в правильном направлении!
            for i in indices:
                token = tokens[i]

                if token.t_name == "(":
                    depth += 1
                    continue
                if token.t_name == ")":
                    depth -= 1
                    continue
                if depth != 0:
                    continue

                # И только теперь проверяем, не совпадает ли текущий токен 
                # с ОДНИМ ИЗ операторов текущей группы приоритета
                for op in operators:
                    # Проверяем глобальный унарник
                    if len(op.operands) == 1 and tokens[0].t_name == op.op_name:
                        depth_unary = 0
                        is_global_unary = True
                        for j, t in enumerate(tokens):
                            if t.t_name == "(": depth_unary += 1
                            elif t.t_name == ")": depth_unary -= 1
                            if depth_unary == 0 and j < len(tokens) - 1 and j > 0:
                                is_global_unary = False
                                break
                        if is_global_unary:
                            continue

                    if token.t_name == op.op_name:
                        return op, i

        # Шаг 2: Если бинарных операторов на этом уровне нет, проверяем унарные функции
        for operators in registry.operator_by_priority:
            for op in operators:
                if len(op.operands) == 1 and tokens[0].t_name == op.op_name:
                    return op, 0

        return None, None

    def __build_node(self, tokens: List["Token"]) -> Node:
        """
        Строим узел по найденному оператору
        """
        op, idx = self.__find_operator(tokens)

        if op is None:
            raise SyntaxError(f"Unable to parse expression: {[t.t_name for t in tokens]}")

        arity = len(op.operands)

        if arity == 2:
            left_tokens = tokens[:idx]
            right_tokens = tokens[idx + 1:]

            if not left_tokens or not right_tokens:
                raise SyntaxError(f"Binary operator '{op.op_name}' missing operand")

            return Node(
                n_value=op,
                operands={
                    op.operands[0]: self.__parse(left_tokens),
                    op.operands[1]: self.__parse(right_tokens),
                }
            )

        if arity == 1:
            # Операнд унарной функции — это всё, что идёт после её имени (индекс + 1)
            value_tokens = tokens[idx + 1:]

            if not value_tokens:
                raise SyntaxError(f"Unary operator '{op.op_name}' missing operand")

            return Node(
                n_value=op,
                operands={op.operands[0]: self.__parse(value_tokens)}
            )

        raise RuntimeError(f"Unsupported operator arity: {arity}")