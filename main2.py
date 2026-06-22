from lib.calculator import Calculator

if __name__ == "__main__":
    # Тест базового примера
    calc = Calculator("2*(10*y +)")
    result = calc.solve()

    print(result)
    print("\n" + "="*40 + "\n")
    print("Вывод для Web-API (Дерево вариантов в JSON):")
    print(result.to_json(indent=2))