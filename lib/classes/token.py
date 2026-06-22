from dataclasses import dataclass
import enum

# тип токена должен отвечать на вопрос: «к какому синтаксическому классу принадлежит этот символ?» а не: «какие именно операторы сюда входят?»
class TokenType(enum.Enum):
    """TokenType(enum.Enum)
    """
    VARIABLE = 0
    NUMBER = 1
    FUNCTION = 2
    OPERATOR = 3
    L_ROUND_BRACKET = 4
    R_ROUND_BRACKET = 5
    ARG_SEPARATOR = 6
    COMPARISON_OPERATOR = 7

@dataclass
class Token:
    """Token
    """

    t_type: TokenType
    t_name: str
