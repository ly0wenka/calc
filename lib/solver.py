from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Any
import copy

from .classes.node import Node
from .transformations.transformation import Step
from .token_operator_registy import registry


def _debug_log(message: str) -> None:
    import os
    if os.environ.get("CALC_DEBUG") == "1":
        print(message)

@dataclass
class SolutionNode:
    expression_str: str
    ast_dict: dict
    available_branches: List[SolutionBranch] = field(default_factory=list)

    def is_final(self) -> bool:
        return not self.available_branches

@dataclass
class SolutionBranch:
    formula_name: str       
    step_description: str   
    next_node: SolutionNode 


class BaseStrategy:
    """Абстрактный класс для глобальных целей решения"""
    name: str = "Общее преобразование"
    
    def can_apply(self, root_node: Node, expr_str: str) -> bool:
        return True

    def filter_allowed_transformations(self, transformations: list, node: Node) -> list:
        """
        ФИЛЬТРАЦИЯ НА ОСНОВЕ РЕЕСТРА И СТРУКТУРЫ: Сверяет тип текущего узла с метаданными.
        """
        # Инициализируем список в самом начале, чтобы ВСЕГДА было что возвращать
        filtered = []
        
        if node is None:
            return filtered
            
        is_node_operator = node.is_operator() if hasattr(node, "is_operator") else False
        has_node_operands = bool(hasattr(node, "operands") and node.operands)
        
        # Если это чистый лист дерева (число/переменная), к нему трансформации не применяем
        if not is_node_operator and not has_node_operands:
            return filtered

        # 1. Вытаскиваем имя оператора (учитываем n_value, get_value, name и ast-dict)
        node_name = None
        
        if hasattr(node, "n_value") and node.n_value is not None:
            if hasattr(node.n_value, "op_name"):
                node_name = str(node.n_value.op_name)
            else:
                node_name = str(node.n_value)
                
        if (not node_name or node_name == "None") and hasattr(node, "get_value") and node.get_value() is not None:
            node_name = str(node.get_value())
            
        if (not node_name or node_name == "None") and hasattr(node, "name") and node.name:
            node_name = str(node.name)
            
        if not node_name or node_name == "None":
            node_dict = node.to_dict() if hasattr(node, "to_dict") else {}
            node_name = node_dict.get("name")

        if not node_name or node_name == "None":
            node_name = "unknown"

        t_name_clean = str(node_name).lower().strip()
        
        # 2. Определяем категорию токена
        from .token_operator_registy import registry
        op_meta = registry.get_operator(node_name)

        if op_meta:
            node_token_type = getattr(op_meta, "token_type", None)
            token_type_str = str(node_token_type).lower() 
        else:
            # Наш фолбек, если в реестре нет точного совпадения
            if t_name_clean in ['+', '-', '*', '/', '^', 'add', 'sub', 'mul', 'div', 'pow']:
                token_type_str = "operator"
            elif t_name_clean in ['sin', 'cos', 'tg', 'ctg', 'sqrt', 'abs', 'ln', 'lg', 'log']:
                token_type_str = "function"
            elif t_name_clean in ['=', '>', '<', '>=', '<=', 'equals']:
                token_type_str = "comparison"
            else:
                token_type_str = "unknown"

        # 3. Фильтруем правила
        for t in transformations:
            t_class_name = t.__class__.__name__.lower()

            if "operator" in token_type_str:
                # Общие запреты для базовой арифметики
                if any(f in t_class_name for f in ["sin", "cos", "tan", "tg", "log", "ln", "lg", "sqrt", "abs"]): 
                    continue
                if any(c in t_class_name for c in ["compare", "logic", "equal", "greater", "less"]): 
                    continue
                
                # Матрица соответствия для арифметических узлов
                operator_mapping = {
                    "+": ["add", "plus", "expand", "distrib", "open"],
                    "add": ["add", "plus", "expand", "distrib", "open"],
                    "-": ["sub", "minus", "expand", "distrib", "open"],
                    "sub": ["sub", "minus", "expand", "distrib", "open"],
                    "*": ["mul", "multiply", "expand", "distrib", "open", "poly"],
                    "mul": ["mul", "multiply", "expand", "distrib", "open", "poly"],
                    "/": ["div", "divide"],
                    "div": ["div", "divide"],
                    "^": ["pow", "power"]
                }
                
                if t_name_clean in operator_mapping:
                    allowed_keywords = operator_mapping[t_name_clean]
                    if not any(kw in t_class_name for kw in allowed_keywords):
                        continue

            elif "function" in token_type_str:
                if any(x in t_class_name for x in ["plus", "add", "minus", "sub", "mul", "div", "pow"]):
                    continue
                if "sin" in t_name_clean and "sin" not in t_class_name: continue
                if "cos" in t_name_clean and "cos" not in t_class_name: continue
                if "tg" in t_name_clean and not any(x in t_class_name for x in ["tg", "tan"]): continue
                if "sqrt" in t_name_clean and "sqrt" not in t_class_name: continue
                if "log" in t_name_clean and "log" not in t_class_name: continue
                if "ln" in t_name_clean and "ln" not in t_class_name: continue
                if "lg" in t_name_clean and "lg" not in t_class_name: continue

            elif "comparison" in token_type_str:
                if not any(x in t_class_name for x in ["compare", "logic", "equal", "greater", "less"]):
                    continue

            # Если тип "unknown", мы не фильтруем жестко, даем шанс правилам выполниться
            filtered.append(t)
            
        return filtered

    def select_best_step(self, steps: List[Step], current_expr: str) -> List[Step]:
        return steps


class SimplifyStrategy(BaseStrategy):
    """Стратегия: Упростить выражение"""
    name: str = "Упростить выражение"

    def can_apply(self, root_node: Node, expr_str: str) -> bool:
        return "=" not in expr_str

    def select_best_step(self, steps: List[Step], current_expr: str) -> List[Step]:
        bad_patterns = ['true', 'false']
        filtered = []
        for s in steps:
            res_str = str(s.node).lower()
            if any(p in res_str for p in bad_patterns) and not any(p in current_expr.lower() for p in bad_patterns):
                continue
            filtered.append(s)
        return filtered


class SolveForVariableStrategy(BaseStrategy):
    """Стратегия: Вычислить/выразить относительно переменной"""
    def __init__(self, variable: str):
        self.variable = variable
        self.name = f"Решить относительно {variable}"

    def can_apply(self, root_node: Node, expr_str: str) -> bool:
        return self.variable in expr_str

    def select_best_step(self, steps: List[Step], current_expr: str) -> List[Step]:
        return steps


class Solver:
    def __init__(self):
        from .transformations.transformation import TransformationMeta
        self.all_transformations = TransformationMeta.get_all()
        
        self.strategies: List[BaseStrategy] = [
            SimplifyStrategy(),
            SolveForVariableStrategy("x"),
            SolveForVariableStrategy("y")
        ]

    def _get_operator_priority(self, op_name: str) -> int:
        for priority_idx, operators in enumerate(registry.operator_by_priority):
            for op in operators:
                if op.op_name == op_name:
                    return priority_idx
        return 999

    def _get_node_representation(self, node: Node) -> str:
        """
        Умная генерация строки на базе AST-словаря с учетом приоритетов.
        Гарантирует, что изменения структуры дерева поменяют и строковый ключ!
        """
        if node is None:
            return ""
        return self._ast_dict_to_str(node.to_dict())

    def _ast_dict_to_str(self, ast_dict: dict, parent_priority: int = -1) -> str:
        if not ast_dict:
            return ""
        node_type = ast_dict.get("type")
        node_name = ast_dict.get("name")

        if node_type == "value" or "operands" not in ast_dict:
            return str(node_name)

        operands = ast_dict["operands"]
        current_priority = self._get_operator_priority(node_name)

        if "left" in operands and "right" in operands:
            left_str = self._ast_dict_to_str(operands["left"], current_priority)
            right_str = self._ast_dict_to_str(operands["right"], current_priority)

            if node_name == "*":
                is_left_num = operands["left"].get("name", "").replace('.', '', 1).isdigit()
                is_right_var = operands["right"].get("name", "").isalpha() and len(operands["right"].get("name", "")) == 1
                if is_left_num and is_right_var:
                    expr = f"{left_str}{right_str}"
                else:
                    expr = f"{left_str} * {right_str}"
            else:
                expr = f"{left_str} {node_name} {right_str}"

            if current_priority < parent_priority:
                return f"({expr})"
            return expr

        elif len(operands) == 1:
            operand_key = list(operands.keys())[0]
            child_str = self._ast_dict_to_str(operands[operand_key], current_priority)
            if str(node_name).isalpha():
                return f"{node_name}({child_str})"
            return f"{node_name}{child_str}"

        return str(node_name)

    def build_solution_space(self, root_node: Node, max_depth: int = 15) -> SolutionNode:
        expr_key = self._get_node_representation(root_node)
        
        root_solution_node = SolutionNode(
            expression_str=expr_key,
            ast_dict=root_node.to_dict()
        )

        active_strategies = [s for s in self.strategies if s.can_apply(root_node, expr_key)]

        # Глобальный пул посещенных состояний, учитывающий имя конкретной стратегии
        visited_nodes: Dict[str, SolutionNode] = {}

        for strategy in active_strategies:
            strategy_sub_tree = self._build_space_recursive(root_node, max_depth, visited_nodes, strategy)
            
            if strategy_sub_tree.available_branches:
                for real_branch in strategy_sub_tree.available_branches:
                    root_solution_node.available_branches.append(SolutionBranch(
                        formula_name=f"[{strategy.name}] -> {real_branch.formula_name}",
                        step_description=real_branch.step_description,
                        next_node=real_branch.next_node
                    ))

        _debug_log(f"[DEBUG] Корневое разделение графа на стратегии: {len(root_solution_node.available_branches)}")
        return root_solution_node

    def _build_space_recursive(
            self, 
            current_node: Node, 
            max_depth: int, 
            visited_nodes: Dict[str, SolutionNode],
            strategy: BaseStrategy
        ) -> SolutionNode:
        raw_expr = self._get_node_representation(current_node)
        cache_key = f"{strategy.name}::{raw_expr}"

        if cache_key in visited_nodes:
            return visited_nodes[cache_key]

        sol_node = SolutionNode(
            expression_str=raw_expr,
            ast_dict=current_node.to_dict() # Передаем актуальный словарь
        )
        visited_nodes[cache_key] = sol_node

        if max_depth <= 0:
            return sol_node

        possible_steps = self.__find_all_global_steps(current_node, strategy)

        for step in possible_steps:
            # ИСПРАВЛЕНИЕ: Сравниваем словари AST, а не только строковые представления
            # Это надежнее отловит реальные изменения структуры
            if step.node.to_dict() == current_node.to_dict():
                continue

            next_sub_tree = self._build_space_recursive(step.node, max_depth - 1, visited_nodes, strategy)
            
            branch = SolutionBranch(
                formula_name=step.step.split(":")[0].strip() if ":" in step.step else "Преобразование",
                step_description=step.step,
                next_node=next_sub_tree # Этот объект уже содержит корректный ast_dict
            )
            sol_node.available_branches.append(branch)
        return sol_node

    def __find_all_global_steps(self, node: Node, strategy: BaseStrategy) -> List[Step]:
        steps: List[Step] = []
        if not node:
            return steps

        # --- ИСПРАВЛЕННЫЙ ДЕБАГ ---
        op_obj = node.get_operator()
        node_val = op_obj.op_name if op_obj else (node.get_value() or "unknown")
        _debug_log(f"\n[SOLVER DEBUG] Проверяем узел: '{node_val}'")

        # 1. СПУСК К ОПЕРАНДАМ И ГЕНЕРАЦИЯ ВАРИАНТОВ
        # Сначала пробуем трансформировать сам текущий узел
        allowed_transformations = strategy.filter_allowed_transformations(self.all_transformations, node)
        for transformation in allowed_transformations:
            try:
                step = transformation.apply(node)
                if step:
                    steps.append(step)
            except:
                continue

        # 2. РЕКУРСИЯ: генерируем варианты через изменение детей
        if node.is_operator() and node.operands:
            for op_name, op_val in node.operands.items():
                if op_val is not None:
                    # Получаем шаги для ребенка
                    child_steps = self.__find_all_global_steps(op_val, strategy)
                    for c_step in child_steps:
                        # Создаем новую версию текущего узла с измененным ребенком
                        new_node = node.copy()
                        new_node.set_child(op_name, c_step.node)
                        steps.append(Step(node=new_node, step=c_step.step))

        # 3. ФИЛЬТРАЦИЯ ДУБЛИКАТОВ И СТРАТЕГИЯ
        # В методе __find_all_global_steps
        # 3. ФИЛЬТРАЦИЯ ДУБЛИКАТОВ И СТРАТЕГИЯ
        unique_steps: List[Step] = []
        seen_ast_dicts = [] 

        for s in steps:
            curr_dict = s.node.to_dict()
            if curr_dict not in seen_ast_dicts:
                seen_ast_dicts.append(curr_dict)
                unique_steps.append(s)
                # ИСПРАВЛЕНИЕ: используем метод класса для лога
                res_str = self._get_node_representation(s.node)
                _debug_log(f"  -> Найдено: {s.step} | Рез: {res_str}")

        return strategy.select_best_step(unique_steps, self._get_node_representation(node))
