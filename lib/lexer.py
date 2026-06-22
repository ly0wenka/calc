from typing import List, Optional

from .classes.token import Token, TokenType
from .token_operator_registy import registry

class Lexer:
    """
    generate List[Token] from string expression. List[Token] need for Parser
    """

    tokens: List[Token] = []

    __expression: str
    __index: int = 0

    def __init__(self, expression: str):
        self.__expression = expression
        self.tokens = self.__tokenize()

    def __tokenize(self) -> List[Token]:
        """
        generate List[Token] from __expression 
        """
        tokens = []
        self.__index = 0

        while self.__index < len(self.__expression):
            c = self.__expression[self.__index]

            if c == " ":
                self.__index += 1
                continue

            if c.isdigit() or c == ".":
                tokens.append(self.__get_digit())
            else:
                # 1. Сначала проверяем, есть ли этот токен/оператор/функция в реестре
                token = self.__check_and_get_token()
                if token:
                    tokens.append(token)
                else:
                    # 2. Если в реестре нет, но это буква — считываем слово целиком (переменную)
                    if c.isalpha():
                        tokens.append(self.__get_word())
                    else:
                        raise SyntaxError(f"Unknown character '{c}' at position {self.__index}")

        return tokens

    def __get_digit(self) -> Token:
        num_str = self.__expression[self.__index]
        self.__index += 1

        while (
            self.__index < len(self.__expression)
            and (
                self.__expression[self.__index].isdigit()
                or self.__expression[self.__index] == "."
            )
        ):
            num_str += self.__expression[self.__index]
            self.__index += 1

        return Token(TokenType.NUMBER, num_str)

    def __get_word(self) -> Token:
        """
        Считывает слово целиком (для переменных вроде 'x' или 'y')
        """
        word_str = self.__expression[self.__index]
        self.__index += 1

        while self.__index < len(self.__expression) and self.__expression[self.__index].isalpha():
            word_str += self.__expression[self.__index]
            self.__index += 1

        # Помечаем это как переменную, а не как функцию
        return Token(TokenType.VARIABLE, word_str)

    def __check_and_get_token(self) -> Optional[Token]:
        # Сортируем токены по длине имени (от длинных к коротким), 
        # чтобы 'sqrt' проверялся раньше, чем переменная 's'
        sorted_tokens = sorted(registry.tokens, key=lambda t: len(t.t_name), reverse=True)
        
        for token in sorted_tokens:
            if self.__expression.startswith(token.t_name, self.__index):
                self.__index += len(token.t_name)
                return Token(token.t_type, token.t_name)

        return None