# from __future__ import annotations
# import re
# import math
# from typing import Optional, List, Tuple
# from .transformation import Transformation, Step
# from classes.node import Node

# # ==========================================
# # УТИЛИТЫ ДЛЯ СИМВОЛЬНОЙ АЛГЕБРАИКИ
# # ==========================================

# class PolynomialHelper:
#     """Вспомогательный класс для разбора строк вида ax^2 + bx + c"""
    
#     @staticmethod
#     def parse_quadratic(expr_str: str) -> Optional[Tuple[float, float, float, str]]:
#         """
#         Парсит квадратный трёхчлен из строки. 
#         Возвращает (a, b, c, var_name) или None.
#         Поддерживает форматы: 'x^2-4', '2*x^2 + 5*x - 3', 't^2 + 2*t + 1'
#         """
#         # Очищаем пробелы
#         s = expr_str.replace(" ", "")
        
#         # Ищем переменную (обычно x, y, t)
#         match_var = re.search(r'([a-zA-Z])\^2', s)
#         if not match_var:
#             return None
#         var = match_var.group(1)

#         # Регулярка для извлечения коэффициентов ax^2 + bx + c
#         # Шаблон ищет три компонента: квадратный, линейный и свободный член
#         quad_pattern = rf"^(?:([+-]?\d*(?:\.\d+)?)\*?{var}\^2)?(?:([+-]?\d*(?:\.\d+)?)\*?{var})?([+-]?\d*(?:\.\d+)?)?$"
#         match = re.match(quad_pattern, s)
        
#         if not match:
#             return None
            
#         raw_a, raw_b, raw_c = match.groups()

#         def parse_coef(raw: Optional[str], default_if_present: float) -> float:
#             if not raw: return 0.0
#             if raw in ("+", ""): return default_if_present
#             if raw == "-": return -default_if_present
#             return float(raw)

#         try:
#             a = parse_coef(raw_a, 1.0) if raw_a is not None or f"{var}^2" in s else 0.0
#             b = parse_coef(raw_b, 1.0) if raw_b is not None or f"{var}" in s else 0.0
#             c = float(raw_c) if raw_c else 0.0
            
#             if a == 0.0:  # Это не квадратное уравнение
#                 return None
                
#             return a, b, c, var
#         except ValueError:
#             return None

#     @staticmethod
#     def format_num(val: float) -> str:
#         """Красивое приведение float к строке"""
#         if val.is_integer():
#             return str(int(val))
#         return str(round(val, 6))


# # ==========================================
# # СЛОЖНЫЕ АЛГЕБРАИЧЕСКИЕ ТРАНСФОРМАЦИИ
# # ==========================================

# class DiscriminantCalculation(Transformation):
#     """
#     Трансформация: Вычисление дискриминанта квадратного уравнения.
#     Срабатывает, если оператор равен 'solve_quadratic' или 'D'.
#     """
#     def __init__(self):
#         # Назначаем высокий приоритет, чтобы формулы отрабатывали раньше базового сложения
#         super().__init__(_operator="discriminant", _description="Расчет дискриминанта D = b^2 - 4ac", priority=10)

#     def apply(self, node: Node) -> Optional[Step]:
#         # Переопределяем apply, чтобы реагировать на специфичный узел уравнения
#         if node.get_value() is None:
#             return None
            
#         parsed = PolynomialHelper.parse_quadratic(node.get_value())
#         if not parsed:
#             return None
            
#         a, b, c, var = parsed
#         D = b**2 - 4*a*c
        
#         # Строим шаги и новую текстовую ноду
#         fmt = PolynomialHelper.format_num
#         step_text = f"Дискриминант: D = ({fmt(b)})^2 - 4*({fmt(a)})*({fmt(c)}) = {fmt(D)}"
        
#         # Возвращаем новое состояние — теперь у нас есть узел с посчитанным D
#         # На фронтенд улетит красивая ветка решения
#         return Step(
#             node=Node(f"D={fmt(D)}"), 
#             step=f"Дискриминант: {step_text}"
#         )


# class FactorizeQuadratic(Transformation):
#     """
#     Трансформация: Разложение квадратного трёхчлена на линейные множители.
#     Пример: x^2 - 5*x + 6  ->  (x - 2)*(x - 3)
#     """
#     def __init__(self):
#         super().__init__(_operator="factorize", _description="Разложение трёхчлена на множители a*(x-x1)(x-x2)", priority=12)

#     def apply(self, node: Node) -> Optional[Step]:
#         val = node.get_value()
#         if not val:
#             return None
            
#         parsed = PolynomialHelper.parse_quadratic(val)
#         if not parsed:
#             return None
            
#         a, b, c, var = parsed
#         D = b**2 - 4*a*c
        
#         if D < 0:
#             return None # Действительных корней нет, разложить в действительных числах нельзя

#         fmt = PolynomialHelper.format_num
        
#         # Ищем корни
#         x1 = (-b + math.sqrt(D)) / (2*a)
#         x2 = (-b - math.sqrt(D)) / (2*a)
        
#         # Формируем строковое представление скобок
#         sign1 = "-" if x1 >= 0 else "+"
#         sign2 = "-" if x2 >= 0 else "+"
        
#         part1 = f"({var}{sign1}{fmt(abs(x1))})"
#         part2 = f"({var}{sign2}{fmt(abs(x2))})"
        
#         coef_str = f"{fmt(a)}*" if a != 1.0 else ""
        
#         if math.isclose(x1, x2):
#             result_expr = f"{coef_str}{part1}^2"
#         else:
#             result_expr = f"{coef_str}{part1}*{part2}"
            
#         return Step(
#             node=Node(result_expr),
#             step=f"Разложение на множители: {val} -> {result_expr} (через корни {fmt(x1)} и {fmt(x2)})"
#         )


# class VariableSubstitution(Transformation):
#     """
#     Трансформация: Метод замены переменной (для биквадратных уравнений).
#     Пример: x^4 - 5*x^2 + 4 = 0  ->  замена t = x^2  ->  t^2 - 5*t + 4 = 0
#     """
#     def __init__(self):
#         super().__init__(_operator="substitution", _description="Введение новой переменной (Замена)", priority=15)

#     def apply(self, node: Node) -> Optional[Step]:
#         val = node.get_value()
#         if not val or "=0" not in val.replace(" ", ""):
#             return None
            
#         s = val.replace(" ", "").replace("=0", "")
        
#         # Ищем паттерн биквадратного уравнения: x^4 и x^2
#         match_var = re.search(r'([a-zA-Z])\^4', s)
#         if not match_var:
#             return None
#         var = match_var.group(1)
        
#         # Переводим выражение в формат квадратного относительно t
#         substituted = s.replace(f"{var}^4", "t^2").replace(f"{var}^2", "t")
        
#         # Проверяем, получилось ли валидное квадратное уравнение
#         if not PolynomialHelper.parse_quadratic(substituted):
#             return None
            
#         result_expr = f"{substituted}=0, где t={var}^2"
        
#         return Step(
#             node=Node(result_expr),
#             step=f"Замена переменной: Пусть t = {var}^2. Получаем уравнение: {substituted} = 0"
#         )


# class MultiplyPolynomials(Transformation):
#     """
#     Трансформация: Перемножение двух линейных скобок (Раскрытие скобок фонтанчиком).
#     Пример: (x+2)*(x-3) -> x^2 - x - 6
#     """
#     def __init__(self):
#         super().__init__(_operator="expand", _description="Раскрытие скобок (перемножение многочленов)", priority=9)

#     def apply(self, node: Node) -> Optional[Step]:
#         # Срабатывает, если узел бинарный (операция умножения)
#         if not node.is_operator():
#             return None
            
#         # Проверяем, что оператор — это именно умножение
#         # Учитываем структуру твоего Node: get_operator() возвращает объект с op_name
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "*":
#             return None
            
#         left_val = node.get("left").get_value() if node.get("left") else None
#         right_val = node.get("right").get_value() if node.get("right") else None
        
#         if not left_val or not right_val:
#             return None
            
#         # Регулярка для разбора простых скобок типа (x+2) или (2*x-3)
#         bracket_pattern = r"^\(?([+-]?\d*\*?[a-zA-Z])?([+-]?\d+)?\)?$"
        
#         # Убираем внешние скобки для парсинга
#         l_match = re.match(bracket_pattern, left_val.strip("()"))
#         r_match = re.match(bracket_pattern, right_val.strip("()"))
        
#         if not l_match or not r_match:
#             return None
            
#         # Внутренний парсер коэффициентов скобки (mx + n)
#         def get_mx_n(match) -> Tuple[float, float, str]:
#             raw_mx, raw_n = match.groups()
#             var = "x"
#             if raw_mx:
#                 var = re.search(r'[a-zA-Z]', raw_mx).group(0)
#                 mx_str = raw_mx.replace(var, "").replace("*", "")
#                 m = 1.0 if mx_str in ("", "+") else (-1.0 if mx_str == "-" else float(mx_str))
#             else:
#                 m = 0.0
#             n = float(raw_n) if raw_n else 0.0
#             return m, n, var

#         m1, n1, var1 = get_mx_n(l_match)
#         m2, n2, var2 = get_mx_n(r_match)
        
#         if var1 != var2 and m1 != 0 and m2 != 0: 
#             return None # Разные переменные пока не перемножаем
            
#         var = var1 if m1 != 0 else var2

#         # Считаем новые коэффициенты: (m1*x + n1) * (m2*x + n2) = (m1*m2)*x^2 + (m1*n2 + n1*m2)*x + (n1*n2)
#         a = m1 * m2
#         b = (m1 * n2) + (n1 * m2)
#         c = n1 * n2
        
#         # Сборка итоговой строки
#         fmt = PolynomialHelper.format_num
#         parts = []
#         if a != 0:
#             parts.append(f"{fmt(a)}*{var}^2" if a != 1 else f"{var}^2")
#         if b != 0:
#             sign = "+" if b > 0 and parts else ""
#             coef = fmt(b) if b != 1 else ""
#             if b == -1: coef = "-"
#             parts.append(f"{sign}{coef}*{var}" if coef not in ("","-") else f"{sign}{coef}{var}")
#         if c != 0 or not parts:
#             sign = "+" if c > 0 and parts else ""
#             parts.append(f"{sign}{fmt(c)}")
            
#         res_expr = "".join(parts).replace("+-", "-").replace("*", "")
        
#         return Step(
#             node=Node(res_expr),
#             step=f"Раскрытие скобок: {left_val}*{right_val} -> {res_expr}"
#         )

# # ==========================================
# # НОВЫЕ МАТЕМАТИЧЕСКИЕ ТРАНСФОРМАЦИИ
# # ==========================================

# # --- Дополнение бинарных операторов ---

# class Pow(SimpleBinaryTransformation):
#     """
#     Возведение в степень: left ^ right -> Число
#     Регистрируем оператор '^'
#     """
#     _operator = "^"

#     def _calculate(self, a: float, b: float) -> float:
#         # Защита от комплексных чисел (например, (-4)^0.5)
#         if a < 0 and not b.is_integer():
#             raise ValueError("Математическая ошибка: возведение отрицательного числа в дробную степень")
#         # Защита от неопределенности 0^0 или 0^-1
#         if a == 0.0 and b <= 0:
#             raise ZeroDivisionError
            
#         return math.pow(a, b)


# # --- Дополнение унарных функций ---

# class Sqrt(SimpleFunctionTransformation):
#     """
#     Квадратный корень: sqrt(value) -> Число
#     Регистрируем оператор 'sqrt'
#     """
#     _operator = "sqrt"

#     def _execute_func(self, val: float) -> float:
#         if val < 0:
#             raise ValueError("Ошибка: квадратный корень из отрицательного числа")
#         return math.sqrt(val)


# class Abs(SimpleFunctionTransformation):
#     """
#     Модуль числа: abs(value) -> Число
#     Регистрируем оператор 'abs' (или можно использовать 'mod', но 'abs' стандартнее)
#     """
#     _operator = "abs"

#     def _execute_func(self, val: float) -> float:
#         return math.fabs(val)


# class Ln(SimpleFunctionTransformation):
#     """
#     Натуральный логарифм: ln(value) -> Число
#     Регистрируем оператор 'ln'
#     """
#     _operator = "ln"

#     def _execute_func(self, val: float) -> float:
#         if val <= 0:
#             raise ValueError("Ошибка: логарифм возможен только для чисел строго больше нуля")
#         return math.log(val)


# class Lg(SimpleFunctionTransformation):
#     """
#     Десятичный логарифм: lg(value) -> Число
#     Регистрируем оператор 'lg'
#     """
#     _operator = "lg"

#     def _execute_func(self, val: float) -> float:
#         if val <= 0:
#             raise ValueError("Ошибка: логарифм возможен только для чисел строго больше нуля")
#         return math.log10(val)

# # ==========================================
# # УМНЫЕ ТРАНСФОРМАЦИИ ДЛЯ КОРНЕЙ И ЛОГАРИФМОВ
# # ==========================================

# class LogDefinition(Transformation):
#     """
#     Трансформация: Снятие логарифма по определению (Потенцирование).
#     Пример: log(2, x^2 - 3*x) = 2  ->  x^2 - 3*x = 2^2
#     """
#     def __init__(self):
#         super().__init__(_operator="log_solve", _description="Снятие логарифма по определению: log_a(b) = c => b = a^c", priority=14)

#     def apply(self, node: Node) -> Optional[Step]:
#         # Проверяем, является ли текущий узел знаком равенства '='
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left_node = node.get("left")
#         right_node = node.get("right")
#         if not left_node or not right_node:
#             return None

#         # Ищем логарифм. Он может быть как слева, так и справа (например, log(2, x) = 3 или 3 = log(2, x))
#         log_node = None
#         result_node = None
        
#         if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "log":
#             log_node = left_node
#             result_node = right_node
#         elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "log":
#             log_node = right_node
#             result_node = left_node

#         if not log_node:
#             return None

#         # У логарифма теперь два операнда: base (основание) и argument (аргумент)
#         base_node = log_node.get("base") or log_node.get("left")
#         arg_node = log_node.get("argument") or log_node.get("right")
        
#         if not base_node or not arg_node:
#             return None

#         base_str = base_node.get_value()
#         arg_str = arg_node.get_value()
#         res_str = result_node.get_value()

#         if not base_str or not arg_str or not res_str:
#             return None

#         # Формируем новое уравнение без логарифма: аргумент = основание ^ результат
#         # Добавляем скобки для безопасности приоритетов операций
#         new_expr = f"{arg_str} = ({base_str})^({res_str})"

#         return Step(
#             node=Node(new_expr),
#             step=f"По определению логарифма переходим к равносильному уравнению: {arg_str} = {base_str}^{res_str}"
#         )


# class SqrtEquationElimination(Transformation):
#     """
#     Трансформация: Возведение иррационального уравнения в квадрат.
#     Пример: sqrt(2*x + 5) = 3  ->  2*x + 5 = 3^2
#     Пример: sqrt(x^2 - 3*x + 4) = 2*x - 2  ->  x^2 - 3*x + 4 = (2*x - 2)^2
#     """
#     def __init__(self):
#         super().__init__(_operator="sqrt_solve", _description="Возведение иррационального уравнения в квадрат", priority=14)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left_node = node.get("left")
#         right_node = node.get("right")
#         if not left_node or not right_node:
#             return None

#         # Ищем корень на верхнем уровне равенства
#         sqrt_node = None
#         other_node = None

#         if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "sqrt":
#             sqrt_node = left_node
#             other_node = right_node
#         elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "sqrt":
#             sqrt_node = right_node
#             other_node = left_node

#         if not sqrt_node:
#             return None

#         # Получаем подкоренное выражение (value) и то, чему корень равен
#         inner_node = sqrt_node.get("value") or sqrt_node.get("left")
#         if not inner_node:
#             return None

#         inner_str = inner_node.get_value()
#         other_str = other_node.get_value()

#         if not inner_str or not other_str:
#             return None

#         # Возводим обе части в квадрат: f(x) = (g(x))^2
#         # Скобки гарантируют, что если g(x) сложный (например, 2x - 2), он возведется целиком
#         new_expr = f"{inner_str} = ({other_str})^2"

#         return Step(
#             node=Node(new_expr),
#             step=f"Избавляемся от радикала, возводя обе части уравнения в квадрат: {inner_str} = ({other_str})^2"
#         )

# class IsolateAndSquareSqrt(Transformation):
#     """
#     Трансформация: Перенос одного из радикалов в правую часть для уединения.
#     Пример: sqrt(x + 3) + sqrt(3*x - 2) = 7  ->  sqrt(x + 3) = 7 - sqrt(3*x - 2)
#     """
#     def __init__(self):
#         super().__init__(_operator="sqrt_isolate", _description="Уединение одного из радикалов", priority=15)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left = node.get("left")
#         right = node.get("right")
#         if not left or not right:
#             return None

#         # Проверяем, что слева у нас сумма/разность, содержащая корень
#         left_op = left.get_operator() if left.is_operator() else None
#         if not left_op or getattr(left_op, "op_name", None) not in ("+", "-"):
#             return None

#         l_left = left.get("left")
#         l_right = left.get("right")

#         # Проверяем, является ли хотя бы один из элементов корнем
#         is_l_sqrt = l_left.is_operator() and getattr(l_left.get_operator(), "op_name", None) == "sqrt"
#         is_r_sqrt = l_right.is_operator() and getattr(l_right.get_operator(), "op_name", None) == "sqrt"

#         if is_l_sqrt and is_r_sqrt:
#             # Переносим правый корень направо, меняя знак
#             sign = "-" if getattr(left_op, "op_name", None) == "+" else "+"
            
#             l_left_str = l_left.get_value() or "sqrt(...)" # Получаем строковое представление поддерева
#             l_right_str = l_right.get_value() or "sqrt(...)"
#             right_str = right.get_value()
            
#             # Строим новое выражение
#             new_expr = f"{l_left_str} = {right_str} {sign} {l_right_str}"
            
#             return Step(
#                 node=Node(new_expr),
#                 step=f"Уединяем один из радикалов: переносим {l_right_str} в правую часть"
#             )
#         return None

# class TrigIdentityCos2(Transformation):
#     """
#     Трансформация: Замена cos(x)^2 на 1 - sin(x)^2 для приведения к одной функции.
#     Пример: 2*(cos(x))^2 - sin(x) - 1 = 0  ->  2*(1 - (sin(x))^2) - sin(x) - 1 = 0
#     """
#     def __init__(self):
#         super().__init__(_operator="trig_identity", _description="Замена cos(x)^2 = 1 - sin(x)^2", priority=16)

#     def apply(self, node: Node) -> Optional[Step]:
#         val = node.get_value()
#         if not val:
#             return None

#         # Ищем паттерн косинуса в квадрате в строке
#         # Поддерживает форматы: cos(x)^2, (cos(x))^2, cos^2(x)
#         cos_patterns = [r"cos\(([a-zA-Z])\)\^2", r"\(cos\(([a-zA-Z])\)\)\^2", r"cos\^2\(([a-zA-Z])\)"]
        
#         match = None
#         for pattern in cos_patterns:
#             match = re.search(pattern, val)
#             if match:
#                 break
                
#         if not match:
#             return None
            
#         var = match.group(1)
        
#         # Делаем замену в строке выражения
#         old_substring = match.group(0)
#         new_substring = f"(1 - (sin({var}))^2)"
        
#         res_expr = val.replace(old_substring, new_substring)
        
#         return Step(
#             node=Node(res_expr),
#             step=f"Используем основное тригонометрическое тождество: заменяем {old_substring} на {new_substring}"
#         )

# # ==========================================
# # УМНЫЕ ТРАНСФОРМАЦИИ ДЛЯ КОРНЕЙ И ЛОГАРИФМОВ
# # ==========================================

# class LogDefinition(Transformation):
#     """
#     Трансформация: Снятие логарифма с произвольным основанием по определению.
#     Пример: log(2, x^2 - 3*x) = 2  ->  x^2 - 3*x = 2^2
#     """
#     def __init__(self):
#         super().__init__(_operator="log_solve", _description="Снятие логарифма по определению: log_a(b) = c => b = a^c", priority=14)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left_node = node.get("left")
#         right_node = node.get("right")
#         if not left_node or not right_node:
#             return None

#         log_node = None
#         result_node = None
        
#         if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "log":
#             log_node = left_node
#             result_node = right_node
#         elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "log":
#             log_node = right_node
#             result_node = left_node

#         if not log_node:
#             return None

#         # Для бинарного log вытаскиваем базовые ветки параметров
#         base_node = log_node.get("base") or log_node.get("left")
#         arg_node = log_node.get("argument") or log_node.get("right")
        
#         if not base_node or not arg_node:
#             return None

#         base_str = base_node.get_value()
#         arg_str = arg_node.get_value()
#         res_str = result_node.get_value()

#         if not base_str or not arg_str or not res_str:
#             return None

#         new_expr = f"{arg_str} = ({base_str})^({res_str})"

#         return Step(
#             node=Node(new_expr),
#             step=f"По определению логарифма переходим к равносильному уравнению: {arg_str} = {base_str}^{res_str}"
#         )


# class LgDefinition(Transformation):
#     """
#     Трансформация: Снятие десятичного логарифма по определению (основание 10).
#     Пример: lg(x^2 - 9) = 1  ->  x^2 - 9 = 10^1
#     """
#     def __init__(self):
#         super().__init__(_operator="lg_solve", _description="Снятие десятичного логарифма: lg(x) = c => x = 10^c", priority=14)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left_node = node.get("left")
#         right_node = node.get("right")
#         if not left_node or not right_node:
#             return None

#         lg_node = None
#         result_node = None
        
#         if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "lg":
#             lg_node = left_node
#             result_node = right_node
#         elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "lg":
#             lg_node = right_node
#             result_node = left_node

#         if not lg_node:
#             return None

#         # Унарный оператор: аргумент лежит в value или left
#         arg_node = lg_node.get("value") or lg_node.get("left")
#         if not arg_node:
#             return None

#         arg_str = arg_node.get_value()
#         res_str = result_node.get_value()

#         if not arg_str or not res_str:
#             return None

#         # Так как это lg, основание всегда жестко равно 10
#         new_expr = f"{arg_str} = 10^({res_str})"

#         return Step(
#             node=Node(new_expr),
#             step=f"По определению десятичного логарифма переходим к уравнению: {arg_str} = 10^{res_str}"
#         )


# class LogSumProperty(Transformation):
#     """
#     Трансформация: Сумма логарифмов с одинаковым основанием (lg) переходит в логарифм произведения.
#     Пример: lg(x - 9) + lg(x) = 1  ->  lg((x - 9) * x) = 1
#     """
#     def __init__(self):
#         super().__init__(_operator="log_sum", _description="Сумма логарифмов: lg(a) + lg(b) = lg(a * b)", priority=13)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left = node.get("left")
#         right = node.get("right")
#         if not left or not right:
#             return None

#         left_op = left.get_operator() if left.is_operator() else None
#         if not left_op or getattr(left_op, "op_name", None) != "+":
#             return None

#         l_left = left.get("left")
#         l_right = left.get("right")
#         if not l_left or not l_right:
#             return None

#         is_l_lg = l_left.is_operator() and getattr(l_left.get_operator(), "op_name", None) == "lg"
#         is_r_lg = l_right.is_operator() and getattr(l_right.get_operator(), "op_name", None) == "lg"

#         if is_l_lg and is_r_lg:
#             arg1_node = l_left.get("value") or l_left.get("left")
#             arg2_node = l_right.get("value") or l_right.get("left")
            
#             if not arg1_node or not arg2_node:
#                 return None

#             arg1_str = arg1_node.get_value()
#             arg2_str = arg2_node.get_value()
#             right_str = right.get_value()

#             if not arg1_str or not arg2_str or not right_str:
#                 return None

#             new_expr = f"lg(({arg1_str}) * ({arg2_str})) = {right_str}"

#             return Step(
#                 node=Node(new_expr),
#                 step=f"Применяем свойство логарифма (сумма переходит в произведение): lg({arg1_str}) + lg({arg2_str}) -> lg(({arg1_str}) * ({arg2_str}))"
#             )
#         return None


# class SqrtEquationElimination(Transformation):
#     """
#     Трансформация: Возведение иррационального уравнения в квадрат.
#     Пример: sqrt(2*x + 5) = 3  ->  2*x + 5 = 3^2
#     """
#     def __init__(self):
#         super().__init__(_operator="sqrt_solve", _description="Возведение иррационального уравнения в квадрат", priority=14)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left_node = node.get("left")
#         right_node = node.get("right")
#         if not left_node or not right_node:
#             return None

#         sqrt_node = None
#         other_node = None

#         if left_node.is_operator() and getattr(left_node.get_operator(), "op_name", None) == "sqrt":
#             sqrt_node = left_node
#             other_node = right_node
#         elif right_node.is_operator() and getattr(right_node.get_operator(), "op_name", None) == "sqrt":
#             sqrt_node = right_node
#             other_node = left_node

#         if not sqrt_node:
#             return None

#         inner_node = sqrt_node.get("value") or sqrt_node.get("left")
#         if not inner_node:
#             return None

#         inner_str = inner_node.get_value()
#         other_str = other_node.get_value()

#         if not inner_str or not other_str:
#             return None

#         new_expr = f"{inner_str} = ({other_str})^2"

#         return Step(
#             node=Node(new_expr),
#             step=f"Избавляемся от радикала, возводя обе части уравнения в квадрат: {inner_str} = ({other_str})^2"
#         )


# class IsolateAndSquareSqrt(Transformation):
#     """
#     Трансформация: Перенос одного из радикалов в правую часть для уединения.
#     Пример: sqrt(x + 3) + sqrt(3*x - 2) = 7  ->  sqrt(x + 3) = 7 - sqrt(3*x - 2)
#     """
#     def __init__(self):
#         super().__init__(_operator="sqrt_isolate", _description="Уединение одного из радикалов", priority=15)

#     def apply(self, node: Node) -> Optional[Step]:
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left = node.get("left")
#         right = node.get("right")
#         if not left or not right:
#             return None

#         left_op = left.get_operator() if left.is_operator() else None
#         if not left_op or getattr(left_op, "op_name", None) not in ("+", "-"):
#             return None

#         l_left = left.get("left")
#         l_right = left.get("right")

#         is_l_sqrt = l_left.is_operator() and getattr(l_left.get_operator(), "op_name", None) == "sqrt"
#         is_r_sqrt = l_right.is_operator() and getattr(l_right.get_operator(), "op_name", None) == "sqrt"

#         if is_l_sqrt and is_r_sqrt:
#             sign = "-" if getattr(left_op, "op_name", None) == "+" else "+"
            
#             l_left_str = l_left.get_value() or "sqrt(...)"
#             l_right_str = l_right.get_value() or "sqrt(...)"
#             right_str = right.get_value()
            
#             new_expr = f"{l_left_str} = {right_str} {sign} {l_right_str}"
            
#             return Step(
#                 node=Node(new_expr),
#                 step=f"Уединяем один из радикалов: переносим {l_right_str} в правую часть"
#             )
#         return None


# class TrigIdentityCos2(Transformation):
#     """
#     Трансформация: Замена cos(x)^2 на 1 - sin(x)^2 для приведения к одной функции.
#     Пример: 2*(cos(x))^2 - sin(x) - 1 = 0  ->  2*(1 - (sin(x))^2) - sin(x) - 1 = 0
#     """
#     def __init__(self):
#         super().__init__(_operator="trig_identity", _description="Замена cos(x)^2 = 1 - sin(x)^2", priority=16)

#     def apply(self, node: Node) -> Optional[Step]:
#         val = node.get_value()
#         if not val:
#             return None

#         cos_patterns = [r"cos\(([a-zA-Z])\)\^2", r"\(cos\(([a-zA-Z])\)\)\^2", r"cos\^2\(([a-zA-Z])\)"]
        
#         match = None
#         for pattern in cos_patterns:
#             match = re.search(pattern, val)
#             if match:
#                 break
                
#         if not match:
#             return None
            
#         var = match.group(1)
        
#         old_substring = match.group(0)
#         new_substring = f"(1 - (sin({var}))^2)"
        
#         res_expr = val.replace(old_substring, new_substring)
        
#         return Step(
#             node=Node(res_expr),
#             step=f"Используем основное тригонометрическое тождество: заменяем {old_substring} на {new_substring}"
#         )

# class FractionEqualsZero(Transformation):
#     """
#     Трансформация: Дробь равна нулю -> Числитель равен нулю.
#     Пример: (sin(2*x) - sin(x)) / lg(x^2 - 3*x + 3) = 0  ->  sin(2*x) - sin(x) = 0
#     """
#     def __init__(self):
#         super().__init__(_operator="fraction_zero", _description="Дробь равна нулю, если её числитель равен нулю", priority=20)

#     def apply(self, node: Node) -> Optional[Step]:
#         # 1. Проверяем, что корень — это знак равенства "="
#         op_obj = node.get_operator()
#         if not op_obj or getattr(op_obj, "op_name", None) != "=":
#             return None

#         left = node.get("left")
#         right = node.get("right")
#         if not left or not right:
#             return None

#         # 2. Проверяем, что правая часть — это ровно "0"
#         if right.get_value() != "0" and right.get_value() != "0.0":
#             return None

#         # 3. Проверяем, что левая часть — это оператор деления "/"
#         left_op = left.get_operator() if left.is_operator() else None
#         if not left_op or getattr(left_op, "op_name", None) != "/":
#             return None

#         # 4. Извлекаем числитель (левый потомок деления)
#         numerator_node = left.get("left")
#         denominator_node = left.get("right")
#         if not numerator_node:
#             return None

#         numerator_str = numerator_node.get_value()
#         denominator_str = denominator_node.get_value() if denominator_node else "знаменатель"

#         if not numerator_str:
#             return None

#         # Формируем новое уравнение: Числитель = 0
#         new_expr = f"{numerator_str} = 0"

#         return Step(
#             node=Node(new_expr),
#             step=f"Дробь равна нулю, когда числитель равен нулю (при условии, что {denominator_str} != 0): {new_expr}"
#         )