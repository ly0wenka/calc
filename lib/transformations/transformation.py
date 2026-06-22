from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Type

import os
import importlib
from dataclasses import dataclass
from typing import List, Optional, Type


def _debug_log(message: str) -> None:
    if os.environ.get("CALC_DEBUG") == "1":
        print(message)

@dataclass
class Step:
    node: "Node"
    step: str


class TransformationMeta(type):
    registry: List[Type["Transformation"]] = []

    def __new__(mcs, name, bases, namespace):
        cls = super().__new__(mcs, name, bases, namespace)

        banned_classes = (
            "Transformation", 
            "SimpleTransformation", 
            "BaseSimpleTransformation",
            "SimpleBinaryTransformation",
            "SimpleComparisonTransformation",
            "SimpleFunctionTransformation"
        )
        if name not in banned_classes and cls not in mcs.registry:
            mcs.registry.append(cls)

        return cls

    @classmethod
    def get_all(mcs) -> List["Transformation"]:
        """
        Автоматически импортирует все файлы из папки transformations, 
        используя контекст текущего пакета для защиты от ModuleNotFoundError.
        """
        # 1. Получаем путь к папке, где лежит этот файл
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Вычисляем имя текущего пакета (например, 'app.core.transformations')
        # __name__ для этого файла будет чем-то вроде 'package.transformations.transformation'
        current_package = ".".join(__name__.split(".")[:-1])

        # 2. Сканируем папку на наличие python-файлов
        for file in os.listdir(current_dir):
            if file.endswith(".py") and file != "__init__.py" and file != os.path.basename(__file__):
                module_name = file[:-3]
                
                # Пытаемся сделать надежный относительный импорт внутри текущего пакета
                try:
                    # Пример: importlib.import_module(".add", package="app.core.transformations")
                    importlib.import_module(f".{module_name}", package=current_package)
                except Exception as e:
                    # Если что-то пошло не так внутри самого файла трансформации (например, синтаксическая ошибка)
                    # мы обязаны увидеть это в консоли, а не молча проглотить!
                    _debug_log(f"[CRITICAL] Не удалось загрузить трансформацию {module_name}: {e}")
                    import traceback
                    if os.environ.get("CALC_DEBUG") == "1":
                        traceback.print_exc()

        # 3. Создаем экземпляры всех зарегистрированных классов
        all_transformations = []
        for cls in mcs.registry:
            try:
                all_transformations.append(cls())
            except Exception as e:
                _debug_log(f"[WARNING] Не удалось создать экземпляр класса {cls.__name__}: {e}")
                continue

        # Полезный лог для контроля Web-API
        _debug_log(f"[DEBUG REGISTRY] Итого успешно зарегистрировано трансформаций: {len(all_transformations)}")

        # 4. Сортируем по приоритету
        return sorted(all_transformations, key=lambda t: getattr(t, "priority", 0))


class Transformation(metaclass=TransformationMeta):
    _operator: str
    _description: str
    priority: int

    def __init__(self, _operator: str = "", _description: str = "", priority: int = 0):
        self._operator = _operator
        self._description = _description
        self.priority = priority

    def _transformation(self, node: "Node") -> Optional["Step"]:
        """Логика трансформации, переопределяемая в наследниках."""
        pass

    def apply(self, node: "Node") -> Optional["Step"]:
        if not node.is_operator():
            return None

        operator = node.get_operator()
        
        # ВОТ ЗДЕСЬ МОЖЕТ БЫТЬ СБОЙ:
        if not operator or getattr(operator, "op_name", None) != self._operator:
            return None

        return self._transformation(node)
