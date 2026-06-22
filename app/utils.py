import re

def to_latex(expr_str: str) -> str:
    """
    Конвертирует обычную строку выражения в базовый формат LaTeX для MathJax.
    """
    if not expr_str:
        return ""
        
    # Заменяем sqrt(x) на \sqrt{x}
    expr_str = re.sub(r'sqrt\((.*?)\)', r'\\sqrt{\1}', expr_str)
    
    # Заменяем ln(x) на \ln(x)
    expr_str = expr_str.replace("ln(", "\\ln(")
    
    # Превращаем простые дроби вида A/B в вертикальные \frac{A}{B}
    expr_str = re.sub(r'([a-zA-Z0-9_\^\{\}]+)/([a-zA-Z0-9_\^\{\}]+)', r'\\frac{\1}{\2}', expr_str)
    
    return expr_str