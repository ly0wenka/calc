from typing import List, Dict, Optional, Set
from .classes.token import TokenType, Token
from .classes.operator import Associativity, Operator

class TokenOperatorRegistry:
    def __init__(self):
        self.operator_by_priority: List[List[Operator]] = [[]]
        self.tokens: List[Token] = []
        self.operators: List[Operator] = []
        # Хранилище для быстрого поиска оператора по его строковому представлению
        self._operators_map: Dict[str, Operator] = {}
        self.__names: Set[str] = set()

    def generate_operator_by_priority(self) -> List[List[Operator]]:
        op_by_pr = [[]]
        if self.operators:
            for op in self.operators:
                if len(op_by_pr) - 1 < op.priority:
                    for _ in range(op.priority - len(op_by_pr) + 1):
                        op_by_pr.append([])
                op_by_pr[op.priority].append(op)
        return op_by_pr

    def append(
                self,
                name: str,
                token_type: TokenType,
                priority: int,
                associativity: Associativity,
                operands: List[str]
            ) -> None:
        self.append_token(token_type, name)
        
        operator_instance = Operator(name, operands, associativity, priority)
        # Сохраняем и тип токена внутри оператора (пригодится для фильтрации)
        operator_instance.token_type = token_type  
        
        self.operators.append(operator_instance)
        self._operators_map[name] = operator_instance
        self.operator_by_priority = self.generate_operator_by_priority()

    def append_token(self, token_type: TokenType, name: str) -> None:
        if name in self.__names:
            raise ValueError(f"Duplicate: {name}")
        self.__names.add(name)
        self.tokens.append(Token(token_type, name))

    def get_operator(self, name: str) -> Optional[Operator]:
        """Возвращает объект оператора/функции по его имени (например '+', 'sin')"""
        return self._operators_map.get(name)


# Инициализация глобального реестра
registry = TokenOperatorRegistry()

registry.append("=", TokenType.COMPARISON_OPERATOR, 0, Associativity.NONE, ["left", "right"])
registry.append(">", TokenType.COMPARISON_OPERATOR, 1, Associativity.NONE, ["left", "right"])
registry.append("<", TokenType.COMPARISON_OPERATOR, 1, Associativity.NONE, ["left", "right"])
registry.append(">=", TokenType.COMPARISON_OPERATOR, 1, Associativity.NONE, ["left", "right"])
registry.append("<=", TokenType.COMPARISON_OPERATOR, 1, Associativity.NONE, ["left", "right"])

registry.append("+", TokenType.OPERATOR, 2, Associativity.LEFT, ["left", "right"])
registry.append("-", TokenType.OPERATOR, 2, Associativity.LEFT, ["left", "right"])

registry.append("*", TokenType.OPERATOR, 3, Associativity.LEFT, ["left", "right"])
registry.append("/", TokenType.OPERATOR, 3, Associativity.LEFT, ["left", "right"])

registry.append("^", TokenType.OPERATOR, 4, Associativity.RIGHT, ["left", "right"])

registry.append("sin", TokenType.FUNCTION, 4, Associativity.RIGHT, ["value"])
registry.append("cos", TokenType.FUNCTION, 4, Associativity.RIGHT, ["value"])
registry.append("tg", TokenType.FUNCTION, 4, Associativity.RIGHT, ["value"])
registry.append("ctg", TokenType.FUNCTION, 4, Associativity.RIGHT, ["value"])

registry.append("sqrt", TokenType.FUNCTION, 5, Associativity.RIGHT, ["value"])
registry.append("abs", TokenType.FUNCTION, 5, Associativity.RIGHT, ["value"])
registry.append("ln", TokenType.FUNCTION, 5, Associativity.RIGHT, ["value"])
registry.append("lg", TokenType.FUNCTION, 5, Associativity.RIGHT, ["value"])
registry.append("log", TokenType.FUNCTION, 5, Associativity.RIGHT, ["base", "argument"])

registry.append_token(TokenType.L_ROUND_BRACKET, "(")
registry.append_token(TokenType.R_ROUND_BRACKET, ")")
registry.append_token(TokenType.ARG_SEPARATOR, ",")