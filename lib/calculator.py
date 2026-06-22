from __future__ import annotations
import json
import copy
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional

from .lexer import Lexer
from .parser import Parser
from .solver import Solver
from .token_operator_registy import registry  # Импортируем реестр для расчёта приоритетов

@dataclass
class SolutionBranchDto:
    """DTO ветки решения для API"""
    formula_name: str
    step_description: str
    next_node: SolutionNodeDto

@dataclass
class SolutionNodeDto:
    """DTO узла графа решений для API"""
    expression_str: str
    ast: dict
    available_branches: List[SolutionBranchDto]

@dataclass
class GraphResult:
    """Объект ответа калькулятора, содержащий граф пространства решений"""
    input_expression: str
    solution_graph: SolutionNodeDto

    def to_dict(self) -> Dict[str, Any]:
        """Преобразует граф в raw python dictionary"""
        return asdict(self)

    def to_json(self, indent: int = None) -> str:
        """Сериализует результат в JSON-строку для передачи по API"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def __repr__(self) -> str:
        """Показ базовой информации в консоли"""
        return f"=== Граф пространства решений для: {self.input_expression} ===\n" \
               f"Корневое состояние: {self.solution_graph.expression_str}\n" \
               f"Доступно успешных путей из корня: {len(self.solution_graph.available_branches)}"


@dataclass
class Calculator:
    expression: str

    def solve(self) -> GraphResult:
        """
        Запускает полный цикл: Лексический анализ -> Парсинг -> Построение графа решений.
        Возвращает структурированный объект GraphResult.
        """
        # 1. Токенизация
        lexer = Lexer(self.expression)
        raw_tokens = lexer.tokens 

        # Автоматическая вставка скрытых знаков умножения (10y -> 10 * y)
        token_list = self._fix_implicit_multiplication(raw_tokens)

        # 2. Построение начального AST
        parser = Parser(token_list)
        tree_root = parser.root_node
        
        # 3. Вычисление и автоматическая фильтрация графа решений через Solver
        root_solution_node = Solver().build_solution_space(tree_root)

        # 4. Рекурсивно переводим внутренние SolutionNode в чистые DTO датаклассы
        dto_graph = self._map_to_dto(root_solution_node)

        return GraphResult(
            input_expression=self.expression,
            solution_graph=dto_graph
        )

    def _get_operator_priority(self, op_name: str) -> int:
        """
        Возвращает числовой приоритет оператора на основе его индекса в registry.
        Чем меньше индекс группы в operator_by_priority, тем ниже приоритет 
        (тем ближе оператор к корню дерева, например, сложение/вычитание).
        """
        for priority_idx, operators in enumerate(registry.operator_by_priority):
            for op in operators:
                if op.op_name == op_name:
                    return priority_idx
        return 999  # Для атомарных значений или неизвестных функций

    def _ast_to_str(self, ast_dict: dict, parent_priority: int = -1) -> str:
        """
        Рекурсивно превращает словарь AST в математическую строку с корректной расстановкой скобок.
        """
        if not ast_dict:
            return ""

        node_type = ast_dict.get("type")
        node_name = ast_dict.get("name")

        # Если это просто число или переменная
        if node_type == "value" or "operands" not in ast_dict:
            return str(node_name)

        operands = ast_dict["operands"]
        current_priority = self._get_operator_priority(node_name)

        # Обработка бинарных операторов (у них два операнда: left и right)
        if "left" in operands and "right" in operands:
            left_str = self._ast_to_str(operands["left"], current_priority)
            right_str = self._ast_to_str(operands["right"], current_priority)

            # Неявное умножение: если это умножение, а левый операнд число, а правый — переменная,
            # мы можем опустить знак '*' для красоты вывода (например, '10y')
            if node_name == "*":
                is_left_num = operands["left"].get("name", "").replace('.', '', 1).isdigit()
                is_right_var = operands["right"].get("name", "").isalpha() and len(operands["right"].get("name", "")) == 1
                if is_left_num and is_right_var:
                    expr = f"{left_str}{right_str}"
                else:
                    expr = f"{left_str} * {right_str}"
            else:
                expr = f"{left_str} {node_name} {right_str}"

            # Если приоритет текущего оператора МЕНЬШЕ родительского, 
            # значит текущий узел должен вычисляться раньше (например, сложение внутри умножения).
            # В таком случае оборачиваем выражение в скобки.
            if current_priority < parent_priority:
                return f"({expr})"
            return expr

        # Обработка унарных операторов/функций (один операнд)
        elif len(operands) == 1:
            operand_key = list(operands.keys())[0]
            child_str = self._ast_to_str(operands[operand_key], current_priority)
            
            # Для стандартных унарников типа минуса или функций sin/cos
            if node_name.isalpha():
                return f"{node_name}({child_str})"
            return f"{node_name}{child_str}"

        return str(node_name)

    def _fix_implicit_multiplication(self, tokens: list) -> list:
        """
        Инжектирует пропущенные операторы '*' на стыках типов токенов.
        """
        if not tokens:
            return tokens

        fixed_tokens = [tokens[0]]
        
        for i in range(1, len(tokens)):
            prev = tokens[i - 1]
            curr = tokens[i]
            
            prev_name = prev.t_name if hasattr(prev, "t_name") else str(prev)
            curr_name = curr.t_name if hasattr(curr, "t_name") else str(curr)
            
            is_prev_num = prev_name.replace('.', '', 1).isdigit() or (hasattr(prev, "is_number") and prev.is_number())
            is_curr_num = curr_name.replace('.', '', 1).isdigit() or (hasattr(curr, "is_number") and curr.is_number())
            
            is_prev_var = prev_name.isalpha() and len(prev_name) == 1
            is_curr_var = curr_name.isalpha() and len(curr_name) == 1

            need_star = False
            
            if is_prev_num and is_curr_var:       
                need_star = True
            elif is_prev_num and curr_name == "(": 
                need_star = True
            elif prev_name == ")" and is_curr_var: 
                need_star = True
            elif prev_name == ")" and is_curr_num: 
                need_star = True
            elif is_prev_var and is_curr_var:     
                need_star = True
            elif prev_name == ")" and curr_name == "(": 
                need_star = True

            if need_star:
                if hasattr(prev, "__class__"):
                    star_token = copy.copy(prev)
                    if hasattr(star_token, "t_name"): 
                        star_token.t_name = "*"
                    if hasattr(star_token, "value"): 
                        star_token.value = "*"
                        
                    for attr_name in ["t_type", "type", "token_type"]:
                        if hasattr(star_token, attr_name):
                            current_type = getattr(star_token, attr_name)
                            if isinstance(current_type, str):
                                setattr(star_token, attr_name, "OPERATOR")
                            else:
                                try:
                                    setattr(star_token, attr_name, current_type.__class__("OPERATOR"))
                                except ValueError:
                                    setattr(star_token, attr_name, "OPERATOR")
                else:
                    star_token = "*"
                
                fixed_tokens.append(star_token)
                
            fixed_tokens.append(curr)
            
        return fixed_tokens

    def _map_to_dto(self, solution_node: SolutionNode, visited=None) -> SolutionNodeDto:
        if visited is None:
            visited = set()
            
        node_id = id(solution_node)
        if node_id in visited:
            # Возвращаем "пустой" узел, если встретили цикл
            return SolutionNodeDto(
                expression_str=solution_node.expression_str, 
                ast={}, 
                available_branches=[]
            )
        visited.add(node_id)

        branches = []
        for branch in solution_node.available_branches:
            branches.append(SolutionBranchDto(
                formula_name=branch.formula_name,
                step_description=branch.step_description,
                next_node=self._map_to_dto(branch.next_node, visited)
            ))

        return SolutionNodeDto(
            expression_str=solution_node.expression_str,
            ast=solution_node.ast_dict,
            available_branches=branches
        )