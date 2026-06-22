from __future__ import annotations
import re
import math
from typing import Optional, List, Tuple, Any
from .transformation import Transformation, Step
from ..classes.node import Node

# ==========================================
# БАЗОВЫЕ КЛАССЫ ТРАНСФОРМАЦИЙ С ЗАЩИТОЙ ОДЗ
# ==========================================

class BaseSimpleTransformation(Transformation):
    """Общий базовый класс с утилитами форматирования"""
    def _format_number(self, value: float) -> str:
        """Убирает .0 у целых чисел и округляет длинные дроби для красивого вывода"""
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Infinity"
        if value.is_integer():
            return str(int(value))
        # Округляем до 10 знаков, чтобы избежать мусора плавающей точки (н-р: 0.1 + 0.2)
        return str(round(value, 10))


class SimpleBinaryTransformation(BaseSimpleTransformation):
    """Для операций с двумя числовыми операндами: left и right -> Число"""
    def __init__(self):
        # Исправлено: Сначала инициализируем имя оператора, затем вызываем super()
        operator_name = getattr(self, "_operator", "unknown")
        super().__init__(_operator=operator_name, _description=f"Вычисление {operator_name}")

    def _calculate(self, a: float, b: float) -> float:
        raise NotImplementedError

    def apply(self, operator_node: Node) -> Optional[Step]:
        # КРИТИЧЕСКИЙ ФИЛЬТР: Если поддерево содержит переменные, не вычисляем в число!
        if not operator_node.is_constant_subtree():
            return None

        left, right = operator_node.get("left"), operator_node.get("right")
        if not left or not right or not left.is_value() or not right.is_value():
            return None

        try:
            l_val, r_val = float(left.get_value()), float(right.get_value())
            raw_res = self._calculate(l_val, r_val)
            
            res_str = self._format_number(raw_res)
            return Step(node=Node(res_str), step=f"{self._format_number(l_val)}{self._operator}{self._format_number(r_val)}={res_str}")
        except ZeroDivisionError:
            return Step(node=Node("NaN"), step="Ошибка: деление на ноль")
        except (ValueError, TypeError):
            return None


class SimpleComparisonTransformation(BaseSimpleTransformation):
    """Для операторов сравнения: left и right -> True/False"""
    def __init__(self):
        operator_name = getattr(self, "_operator", "unknown")
        super().__init__(_operator=operator_name, _description=f"Сравнение {operator_name}")

    def _compare(self, a: float, b: float) -> bool:
        raise NotImplementedError

    def apply(self, operator_node: Node) -> Optional[Step]:
        if not operator_node.is_constant_subtree():
            return None

        left, right = operator_node.get("left"), operator_node.get("right")
        if not left or not right or not left.is_value() or not right.is_value():
            return None

        try:
            l_val, r_val = float(left.get_value()), float(right.get_value())
            res_bool = self._compare(l_val, r_val)
            
            res_str = "true" if res_bool else "false"
            return Step(node=Node(res_str), step=f"{self._format_number(l_val)} {self._operator} {self._format_number(r_val)} -> {res_str}")
        except (ValueError, TypeError):
            return None


class SimpleFunctionTransformation(BaseSimpleTransformation):
    """Для унарных функций: value -> Число"""
    def __init__(self):
        operator_name = getattr(self, "_operator", "unknown")
        super().__init__(_operator=operator_name, _description=f"Вычисление функции {operator_name}")

    def _execute_func(self, val: float) -> float:
        raise NotImplementedError

    def apply(self, operator_node: Node) -> Optional[Step]:
        # ЗАЩИТА ОТ NaN: Если внутри sin(x) или sqrt(x) есть переменная — выходим!
        if not operator_node.is_constant_subtree():
            return None

        arg = operator_node.get("value") or operator_node.get("left") or operator_node.get("right")
        if not arg or not arg.is_value():
            return None

        try:
            arg_val = float(arg.get_value())
            raw_res = self._execute_func(arg_val)
            
            res_str = self._format_number(raw_res)
            return Step(node=Node(res_str), step=f"{self._operator}({self._format_number(arg_val)})={res_str}")
        except ValueError:
            return Step(node=Node("NaN"), step=f"Ошибка области определения в {self._operator}")
        except (TypeError, ZeroDivisionError):
            return None

# ==========================================
# КОНКРЕТНЫЕ РЕАЛИЗАЦИИ ОПЕРАТОРОВ
# ==========================================

class Add(SimpleBinaryTransformation):
    _operator = "+"
    def _calculate(self, a: float, b: float) -> float: return a + b

class Sub(SimpleBinaryTransformation):
    _operator = "-"
    def _calculate(self, a: float, b: float) -> float: return a - b

class Mul(SimpleBinaryTransformation):
    _operator = "*"
    def _calculate(self, a: float, b: float) -> float: return a * b

class Div(SimpleBinaryTransformation): 
    _operator = "/"
    def _calculate(self, a: float, b: float) -> float:
        if b == 0: raise ZeroDivisionError
        return a / b

class Equals(SimpleComparisonTransformation):
    _operator = "="
    def _compare(self, a: float, b: float) -> bool: return math.isclose(a, b)

class Greater(SimpleComparisonTransformation):
    _operator = ">"
    def _compare(self, a: float, b: float) -> bool: return a > b

class Less(SimpleComparisonTransformation):
    _operator = "<"
    def _compare(self, a: float, b: float) -> bool: return a < b

class GreaterOrEqual(SimpleComparisonTransformation):
    _operator = ">="
    def _compare(self, a: float, b: float) -> bool: return a >= b

class LessOrEqual(SimpleComparisonTransformation):
    _operator = "<="
    def _compare(self, a: float, b: float) -> bool: return a <= b

class Pow(SimpleBinaryTransformation):
    _operator = "^"
    def _calculate(self, a: float, b: float) -> float:
        if a < 0 and not b.is_integer():
            raise ValueError("Возведение отрицательного числа в дробную степень")
        if a == 0.0 and b <= 0:
            raise ZeroDivisionError
        return math.pow(a, b)

# --- Функции ---
class Sin(SimpleFunctionTransformation):
    _operator = "sin"
    def _execute_func(self, val: float) -> float: return math.sin(val)

class Cos(SimpleFunctionTransformation):
    _operator = "cos"
    def _execute_func(self, val: float) -> float: return math.cos(val)

class Tg(SimpleFunctionTransformation): 
    _operator = "tg"
    def _execute_func(self, val: float) -> float:
        if math.isclose(math.cos(val), 0.0, abs_tol=1e-9): raise ZeroDivisionError
        return math.tan(val)

class Ctg(SimpleFunctionTransformation): 
    _operator = "ctg"
    def _execute_func(self, val: float) -> float:
        if math.isclose(math.sin(val), 0.0, abs_tol=1e-9): raise ZeroDivisionError
        return 1.0 / math.tan(val)

class Sqrt(SimpleFunctionTransformation):
    _operator = "sqrt"
    def _execute_func(self, val: float) -> float:
        if val < 0: raise ValueError("Корень из отрицательного числа")
        return math.sqrt(val)

class Abs(SimpleFunctionTransformation):
    _operator = "abs"
    def _execute_func(self, val: float) -> float: return math.fabs(val)

class Ln(SimpleFunctionTransformation):
    _operator = "ln"
    def _execute_func(self, val: float) -> float:
        if val <= 0: raise ValueError("Логарифм <= 0")
        return math.log(val)

class Lg(SimpleFunctionTransformation):
    _operator = "lg"
    def _execute_func(self, val: float) -> float:
        if val <= 0: raise ValueError("Логарифм <= 0")
        return math.log10(val)

# ==========================================
# УТИЛИТЫ ДЛЯ СИМВОЛЬНОЙ АЛГЕБРАИКИ
# ==========================================

class PolynomialHelper:
    """Вспомогательный класс для разбора строк вида ax^2 + bx + c"""
    @staticmethod
    def parse_quadratic(expr_str: str) -> Optional[Tuple[float, float, float, str]]:
        s = expr_str.replace(" ", "")
        match_var = re.search(r'([a-zA-Z])\^2', s)
        if not match_var:
            return None
        var = match_var.group(1)

        quad_pattern = rf"^(?:([+-]?\d*(?:\.\d+)?)\*?{var}\^2)?(?:([+-]?\d*(?:\.\d+)?)\*?{var})?([+-]?\d*(?:\.\d+)?)?$"
        match = re.match(quad_pattern, s)
        if not match:
            return None
            
        raw_a, raw_b, raw_c = match.groups()

        def parse_coef(raw: Optional[str], default_if_present: float) -> float:
            if not raw: return 0.0
            if raw in ("+", ""): return default_if_present
            if raw == "-": return -default_if_present
            return float(raw)

        try:
            a = parse_coef(raw_a, 1.0) if raw_a is not None or f"{var}^2" in s else 0.0
            b = parse_coef(raw_b, 1.0) if raw_b is not None or f"{var}" in s else 0.0
            c = float(raw_c) if raw_c else 0.0
            
            if a == 0.0: 
                return None
            return a, b, c, var
        except ValueError:
            return None

    @staticmethod
    def format_num(val: float) -> str:
        if val.is_integer():
            return str(int(val))
        return str(round(val, 6))


# ==========================================
# СЛОЖНЫЕ АЛГЕБРАИЧЕСКИЕ ТРАНСФОРМАЦИИ
# ==========================================

class DiscriminantCalculation(Transformation):
    def __init__(self):
        super().__init__(_operator="discriminant", _description="Расчет дискриминанта D = b^2 - 4ac", priority=10)

    def apply(self, node: Node) -> Optional[Step]:
        # ВНИМАНИЕ: Если str(node) возвращает дамп дерева, замените на метод инфиксной строки, например node.to_expr_str()
        val = str(node) if node.is_operator() else node.get_value()
        if not val:
            return None
            
        parsed = PolynomialHelper.parse_quadratic(val)
        if not parsed:
            return None
            
        a, b, c, var = parsed
        D = b**2 - 4*a*c
        
        fmt = PolynomialHelper.format_num
        step_text = f"Дискриминант: D = ({fmt(b)})^2 - 4*({fmt(a)})*({fmt(c)}) = {fmt(D)}"
        
        return Step(
            node=Node(f"D={fmt(D)}"), 
            step=f"Дискриминант: {step_text}"
        )


class FactorizeQuadratic(Transformation):
    def __init__(self):
        super().__init__(_operator="factorize", _description="Разложение трёхчлена на множители a*(x-x1)(x-x2)", priority=12)

    def apply(self, node: Node) -> Optional[Step]:
        val = str(node) if node.is_operator() else node.get_value()
        if not val:
            return None
            
        parsed = PolynomialHelper.parse_quadratic(val)
        if not parsed:
            return None
            
        a, b, c, var = parsed
        D = b**2 - 4*a*c
        
        if D < 0:
            return None 

        fmt = PolynomialHelper.format_num
        x1 = (-b + math.sqrt(D)) / (2*a)
        x2 = (-b - math.sqrt(D)) / (2*a)
        
        sign1 = "-" if x1 >= 0 else "+"
        sign2 = "-" if x2 >= 0 else "+"
        
        part1 = f"({var}{sign1}{fmt(abs(x1))})"
        part2 = f"({var}{sign2}{fmt(abs(x2))})"
        coef_str = f"{fmt(a)}*" if a != 1.0 else ""
        
        if math.isclose(x1, x2):
            result_expr = f"{coef_str}{part1}^2"
        else:
            result_expr = f"{coef_str}{part1}*{part2}"
            
        return Step(
            node=Node(result_expr),
            step=f"Разложение на множители: {val} -> {result_expr} (через корни {fmt(x1)} и {fmt(x2)})"
        )


class VariableSubstitution(Transformation):
    def __init__(self):
        super().__init__(_operator="substitution", _description="Введение новой переменной (Замена)", priority=15)

    def apply(self, node: Node) -> Optional[Step]:
        val = str(node) if node.is_operator() else node.get_value()
        if not val or "=0" not in val.replace(" ", ""):
            return None
            
        s = val.replace(" ", "").replace("=0", "")
        match_var = re.search(r'([a-zA-Z])\^4', s)
        if not match_var:
            return None
        var = match_var.group(1)
        
        substituted = s.replace(f"{var}^4", "t^2").replace(f"{var}^2", "t")
        if not PolynomialHelper.parse_quadratic(substituted):
            return None
            
        result_expr = f"{substituted}=0, где t={var}^2"
        return Step(
            node=Node(result_expr),
            step=f"Замена переменной: Пусть t = {var}^2. Получаем уравнение: {substituted} = 0"
        )


class MultiplyPolynomials(Transformation):
    def __init__(self):
        super().__init__(_operator="expand", _description="Раскрытие скобок (перемножение многочленов)", priority=9)

    def apply(self, node: Node) -> Optional[Step]:
        if not node.is_operator():
            return None
            
        op_obj = node.get_operator()
        if not op_obj or getattr(op_obj, "op_name", None) != "*":
            return None
            
        left_val = str(node.get("left")) if node.get("left") else None
        right_val = str(node.get("right")) if node.get("right") else None
        
        if not left_val or not right_val:
            return None
            
        bracket_pattern = r"^\(?([+-]?\d*\*?[a-zA-Z])?([+-]?\d+)?\)?$"
        l_match = re.match(bracket_pattern, left_val.strip("()").replace(" ", ""))
        r_match = re.match(bracket_pattern, right_val.strip("()").replace(" ", ""))
        
        if not l_match or not r_match:
            return None
            
        def get_mx_n(match) -> Tuple[float, float, str]:
            raw_mx, raw_n = match.groups()
            var = "x"
            if raw_mx:
                var = re.search(r'[a-zA-Z]', raw_mx).group(0)
                mx_str = raw_mx.replace(var, "").replace("*", "")
                m = 1.0 if mx_str in ("", "+") else (-1.0 if mx_str == "-" else float(mx_str))
            else:
                m = 0.0
            n = float(raw_n) if raw_n else 0.0
            return m, n, var

        m1, n1, var1 = get_mx_n(l_match)
        m2, n2, var2 = get_mx_n(r_match)
        
        if var1 != var2 and m1 != 0 and m2 != 0: 
            return None 
            
        var = var1 if m1 != 0 else var2

        a = m1 * m2
        b = (m1 * n2) + (n1 * m2)
        c = n1 * n2
        
        fmt = PolynomialHelper.format_num
        parts = []
        if a != 0:
            parts.append(f"{fmt(a)}*{var}^2" if a != 1 else f"{var}^2")
        if b != 0:
            sign = "+" if b > 0 and parts else ""
            coef = fmt(b) if b != 1 else ""
            if b == -1: coef = "-"
            parts.append(f"{sign}{coef}*{var}" if coef not in ("","-") else f"{sign}{coef}{var}")
        if c != 0 or not parts:
            sign = "+" if c > 0 and parts else ""
            parts.append(f"{sign}{fmt(c)}")
            
        res_expr = "".join(parts).replace("+-", "-").replace("*", "")
        return Step(
            node=Node(res_expr),
            step=f"Раскрытие скобок: {left_val}*{right_val} -> {res_expr}"
        )


class LogDefinition(Transformation):
    def __init__(self):
        super().__init__(_operator="log_solve", _description="Снятие логарифма по определению: log_a(b) = c => b = a^c", priority=14)

    def apply(self, node: Node) -> Optional[Step]:
        op_obj = node.get_operator()
        if not op_obj or getattr(op_obj, "op_name", None) != "=":
            return None

        left_node = node.get("left")
        right_node = node.get("right")
        if not left_node or not right_node:
            return None

        log_node = None
        result_node = None
        
        if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "log":
            log_node = left_node
            result_node = right_node
        elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "log":
            log_node = right_node
            result_node = left_node

        if not log_node:
            return None

        base_node = log_node.get("base") or log_node.get("left")
        arg_node = log_node.get("argument") or log_node.get("right")
        
        if not base_node or not arg_node:
            return None

        base_str = str(base_node) if base_node.is_operator() else base_node.get_value()
        arg_str = str(arg_node) if arg_node.is_operator() else arg_node.get_value()
        res_str = str(result_node) if result_node.is_operator() else result_node.get_value()

        if not base_str or not arg_str or not res_str:
            return None

        new_expr = f"{arg_str} = ({base_str})^({res_str})"
        return Step(
            node=Node(new_expr),
            step=f"По определению логарифма переходим к равносильному уравнению: {arg_str} = {base_str}^{res_str}"
        )


class LgDefinition(Transformation):
    def __init__(self):
        super().__init__(_operator="lg_solve", _description="Снятие десятичного логарифма: lg(x) = c => x = 10^c", priority=14)

    def apply(self, node: Node) -> Optional[Step]:
        op_obj = node.get_operator()
        if not op_obj or getattr(op_obj, "op_name", None) != "=":
            return None

        left_node = node.get("left")
        right_node = node.get("right")
        if not left_node or not right_node:
            return None

        lg_node = None
        result_node = None
        
        if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "lg":
            lg_node = left_node
            result_node = right_node
        elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "lg":
            lg_node = right_node
            result_node = left_node

        if not lg_node:
            return None

        arg_node = lg_node.get("value") or lg_node.get("left")
        if not arg_node:
            return None

        arg_str = str(arg_node) if arg_node.is_operator() else arg_node.get_value()
        res_str = str(result_node) if result_node.is_operator() else result_node.get_value()

        if not arg_str or not res_str:
            return None

        new_expr = f"{arg_str} = 10^({res_str})"
        return Step(
            node=Node(new_expr),
            step=f"По определению десятичного логарифма переходим к уравнению: {arg_str} = 10^{res_str}"
        )


class LogSumProperty(Transformation):
    def __init__(self):
        super().__init__(_operator="log_sum", _description="Сумма логарифмов: lg(a) + lg(b) = lg(a * b)", priority=13)

    def apply(self, node: Node) -> Optional[Step]:
        op_obj = node.get_operator()
        if not op_obj or getattr(op_obj, "op_name", None) != "=":
            return None

        left = node.get("left")
        right = node.get("right")
        if not left or not right:
            return None

        left_op = left.get_operator() if left.is_operator() else None
        if not left_op or getattr(left_op, "op_name", None) != "+":
            return None

        l_left = left.get("left")
        l_right = left.get("right")
        if not l_left or not l_right:
            return None

        is_l_lg = l_left.is_operator() and getattr(l_left.get_operator(), "op_name", None) == "lg"
        is_r_lg = l_right.is_operator() and getattr(l_right.get_operator(), "op_name", None) == "lg"

        if is_l_lg and is_r_lg:
            arg1_node = l_left.get("value") or l_left.get("left")
            arg2_node = l_right.get("value") or l_right.get("left")
            
            if not arg1_node or not arg2_node:
                return None

            arg1_str = str(arg1_node) if arg1_node.is_operator() else arg1_node.get_value()
            arg2_str = str(arg2_node) if arg2_node.is_operator() else arg2_node.get_value()
            right_str = str(right) if right.is_operator() else right.get_value()

            if not arg1_str or not arg2_str or not right_str:
                return None

            new_expr = f"lg(({arg1_str}) * ({arg2_str})) = {right_str}"
            return Step(
                node=Node(new_expr),
                step=f"Применяем свойство логарифма (сумма переходит в произведение): lg({arg1_str}) + lg({arg2_str}) -> lg(({arg1_str}) * ({arg2_str}))"
            )
        return None


class SqrtEquationElimination(Transformation):
    def __init__(self):
        super().__init__(_operator="sqrt_solve", _description="Возведение иррационального уравнения в квадрат", priority=14)

    def apply(self, node: Node) -> Optional[Step]:
        op_obj = node.get_operator()
        if not op_obj or getattr(op_obj, "op_name", None) != "=":
            return None

        left_node = node.get("left")
        right_node = node.get("right")
        if not left_node or not right_node:
            return None

        sqrt_node = None
        other_node = None

        if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "sqrt":
            sqrt_node = left_node
            other_node = right_node
        elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "sqrt":
            sqrt_node = right_node
            other_node = left_node

        if not sqrt_node:
            return None

        inner_node = sqrt_node.get("value") or sqrt_node.get("left")
        if not inner_node:
            return None

        inner_str = str(inner_node) if inner_node.is_operator() else inner_node.get_value()
        other_str = str(other_node) if other_node.is_operator() else other_node.get_value()

        if not inner_str or not other_str:
            return None

        new_expr = f"{inner_str} = ({other_str})^2"
        return Step(
            node=Node(new_expr),
            step=f"Избавляемся от радикала, возводя обе части уравнения в квадрат: {inner_str} = ({other_str})^2"
        )


class IsolateAndSquareSqrt(Transformation):
    def __init__(self):
        super().__init__(_operator="sqrt_isolate", _description="Уединение одного из радикалов", priority=15)

    def apply(self, node: Node) -> Optional[Step]:
        op_obj = node.get_operator()
        if not op_obj or getattr(op_obj, "op_name", None) != "=":
            return None

        left = node.get("left")
        right = node.get("right")
        if not left or not right:
            return None

        left_op = left.get_operator() if left.is_operator() else None
        if not left_op or getattr(left_op, "op_name", None) not in ("+", "-"):
            return None

        l_left = left.get("left")
        l_right = left.get("right")
        
        # Исправлено: Чистая и безопасная проверка существования дочерних узлов
        if not l_left or not l_right:
            return None

        is_l_sqrt = l_left.is_operator() and getattr(l_left.get_operator(), "op_name", None) == "sqrt"
        is_r_sqrt = l_right.is_operator() and getattr(l_right.get_operator(), "op_name", None) == "sqrt"

        if is_l_sqrt and is_r_sqrt:
            sign = "-" if getattr(left_op, "op_name", None) == "+" else "+"
            
            l_left_str = str(l_left) if l_left.is_operator() else l_left.get_value()
            l_right_str = str(l_right) if l_right.is_operator() else l_right.get_value()
            right_str = str(right) if right.is_operator() else right.get_value()
            
            if not right_str:
                return None
                
            new_expr = f"{l_left_str} = {right_str} {sign} {l_right_str}"
            return Step(
                node=Node(new_expr),
                step=f"Уединяем один из радикалов: переносим {l_right_str} в правую часть"
            )
        return None


class TrigIdentityCos2(Transformation):
    def __init__(self):
        super().__init__(_operator="trig_identity", _description="Замена cos(x)^2 = 1 - sin(x)^2", priority=16)

    def apply(self, node: Node) -> Optional[Step]:
        val = str(node) if node.is_operator() else node.get_value()
        if not val:
            return None

        cos_patterns = [r"cos\(([a-zA-Z])\)\^2", r"\(cos\(([a-zA-Z])\)\)\^2", r"cos\^2\(([a-zA-Z])\)"]
        
        match = None
        for pattern in cos_patterns:
            match = re.search(pattern, val)
            if match:
                break
                
        if not match:
            return None
            
        var = match.group(1)
        old_substring = match.group(0)
        new_substring = f"(1 - (sin({var}))^2)"
        
        res_expr = val.replace(old_substring, new_substring)
        return Step(
            node=Node(res_expr),
            step=f"Используем основное тригонометрическое тождество: заменяем {old_substring} на {new_substring}"
        )

class FractionReduction(Transformation):
    """Сокращение дроби: (a*x) / (b*x) -> a / b"""
    def __init__(self):
        super().__init__(_operator="reduce_fraction", _description="Сокращение дроби на общий множитель", priority=8)

    def apply(self, node: Node) -> Optional[Step]:
        if not node.is_operator() or node.get_operator().op_name != "/":
            return None
        
        left, right = node.get("left"), node.get("right")
        # Ищем общие множители в числителе и знаменателе
        # Упрощенная реализация для выражений вида (A*B) / (C*B)
        if left.is_operator() and left.get_operator().op_name == "*" and \
           right.is_operator() and right.get_operator().op_name == "*":
            
            # Логика: если у них есть одинаковый операнд, сокращаем
            # (Это требует более сложной реализации поиска в AST, здесь упрощенный пример)
            return None 
        return None

class MoveTermAcrossEquality(Transformation):
    """Перенос слагаемого через знак равенства: a + b = c -> a = c - b"""
    def __init__(self):
        super().__init__(_operator="move_term", _description="Перенос слагаемого через знак равенства", priority=7)

    def apply(self, node: Node) -> Optional[Step]:
        if not node.is_operator() or node.get_operator().op_name != "=":
            return None
        
        left, right = node.get("left"), node.get("right")
        # Если слева сумма: (A + B) = C -> A = C - B
        if left.is_operator() and left.get_operator().op_name == "+":
            A, B = left.get("left"), left.get("right")
            # Создаем новое дерево: A = (Right - B)
            new_right = Node(name="-", type="operator", operands={"left": right, "right": B})
            new_node = Node(name="=", type="operator", operands={"left": A, "right": new_right})
            return Step(node=new_node, step=f"Перенос слагаемого {B} в правую часть с изменением знака")
        return None

import copy

class DistributiveLaw(Transformation):
    def __init__(self):
        super().__init__(_operator="distribute", _description="Раскрытие скобок", priority=20)

    def apply(self, node: Node) -> Optional[Step]:
        # 1. Мы ищем структуру: node = A * (B + C)
        if not node.is_operator() or node.get_operator().op_name != "*":
            return None
        
        # Левый операнд - A, Правый операнд - (B + C)
        A = node.get("left")
        sum_node = node.get("right")
        
        if not sum_node or not sum_node.is_operator() or sum_node.get_operator().op_name != "+":
            return None
            
        B = sum_node.get("left")
        C = sum_node.get("right")
        
        # 2. Создаем структуру: (A * B) + (A * C)
        term1 = Node(n_value="*", operands={"left": A.copy(), "right": B.copy()})
        term2 = Node(n_value="*", operands={"left": A.copy(), "right": C.copy()})
        
        new_node = Node(n_value="+", operands={"left": term1, "right": term2})
        
        return Step(node=new_node, step="Раскрытие скобок: A*(B+C) -> A*B + A*C")