
import json
from pathlib import Path

rubrics_dir = Path(__file__).resolve().parent / "rubrics"

files = [
    "python_rubric.json",
    "hci_rubric.json"
]

for filename in files:
    file_path = rubrics_dir / filename

    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        total_weight = sum(
            criterion["weight"]
            for criterion in data["criteria"]
        )

        print(f"\n{filename}: OK")
        print(f"Сумма весов: {total_weight}")

        if total_weight == data["total_score"]:
            print("Критерии проверены успешно!")
        else:
            print("ОШИБКА: сумма весов не совпадает с total_score!")

    except FileNotFoundError:
        print(f"\nОШИБКА: файл {filename} не найден!")

    except (json.JSONDecodeError, KeyError, TypeError) as error:
        print(f"\nОШИБКА в {filename}: {error}")
