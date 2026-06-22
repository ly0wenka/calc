import os
import json
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

# Импорт внутренней логики
from lib.calculator import Calculator
from app.utils import to_latex

app = FastAPI()

# Определяем базовую директорию проекта (где лежит этот файл), чтобы пути не ломались
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Подключаем папку assets для статики (абсолютный путь)
assets_path = os.path.join(BASE_DIR, "app", "assets")
app.mount("/assets", StaticFiles(directory=assets_path), name="assets")

def solve_expression(expression: str) -> str:
    # Метод solve() возвращает SolutionNode, сериализуем его структуру в JSON строку
    # Если у вас у Calculator.solve() возвращается объект, у которого есть .to_json() — вызываем его.
    # Если нет, обычно это делается через кастомный метод или json.dumps. 
    # Предполагаем, что .to_json() реализован.
    return Calculator(expression).solve().to_json(indent=2)

@app.get("/", response_class=HTMLResponse)
async def index(expr: str = "y^3+ln(27)/y-2=y"):
    raw_json_str = solve_expression(expr)
    data = json.loads(raw_json_str)
    
    # Извлекаем данные из ответа (учитываем, что Calculator возвращает SolutionNode граф в корне)
    # Если в корне JSON лежит SolutionNode напрямую:
    solution_graph = data.get("solution_graph") if "solution_graph" in data else data
    
    input_expr = data.get("input_expression", expr)
    main_latex = to_latex(input_expr)
    
    branches = solution_graph.get("available_branches", [])
    processed_steps = []
    
    # Проверяем, есть ли готовый ответ в корне (на случай простых выражений)
    final_result = data.get("result") or data.get("output_expression")
    
    if not branches and final_result:
        # Искусственно создаем один шаг с финальным ответом
        processed_steps.append({
            "id": 0,
            "formula_name": "Финальный ответ",
            "description": to_latex("Вычисление арифметического выражения"),
            "next_expression": to_latex(str(final_result))
        })
    else:
        # Парсим ветки дерева вариантов (SolutionBranch)
        for idx, branch in enumerate(branches):
            # Поля класса SolutionBranch: formula_name, step_description, next_node
            formula_name = branch.get("formula_name", f"Вариант {idx+1}")
            desc = branch.get("step_description", "")
            
            next_node = branch.get("next_node", {})
            next_expr_raw = next_node.get("expression_str", "") if next_node else ""
            
            # Страховочный фолбек, если инфиксный принтер вернул пустую строку
            if not next_expr_raw or "Node" in next_expr_raw:
                next_expr_raw = expr 
                
            processed_steps.append({
                "id": idx,
                "formula_name": formula_name,
                "description": to_latex(desc),
                "next_expression": to_latex(next_expr_raw)
            })

    # Читаем HTML шаблон по абсолютному пути
    template_path = os.path.join(BASE_DIR, "app", "templates", "index.html")
    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()
        
    # Подставляем данные в плейсхолдеры шаблона
    html_content = html_content.replace("__EXPR__", expr)
    html_content = html_content.replace("__MAIN_LATEX__", main_latex)
    html_content = html_content.replace("__STEPS_COUNT__", str(len(processed_steps)))
    html_content = html_content.replace("__STEPS_DATA_JSON__", json.dumps(processed_steps, ensure_ascii=False))

    return html_content

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)