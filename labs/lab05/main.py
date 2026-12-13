import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from labs.lab05.analysis import (
    COLUMNS,
    build_group_summary,
    build_summary,
    clean_records,
)
from labs.lab05.parsing import parse_page
from shared.student import VARIANT_NUMBER

# Поріг місячної орендної плати для варіанта 2
THRESHOLD = 20000

# Назви вхідних HTML-файлів
INPUT_FILES = ("page_1.html", "page_2.html")


# Функція для обробки аргументів командного рядка
def parse_args():
    parser = argparse.ArgumentParser(description="Аналіз оголошень про оренду житла")

    # Аргумент для каталогу вхідних файлів
    parser.add_argument(
        "--input-dir",
        required=True,
        type=Path,
        help="Каталог з HTML-файлами",
    )

    # Аргумент для каталогу результатів
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="Каталог для збереження результатів",
    )

    return parser.parse_args()


# Функція для читання та парсингу HTML-файлів
def read_records(input_dir):
    records = []

    # Читаємо файли у визначеному порядку
    for filename in INPUT_FILES:
        path = input_dir / filename

        # Зчитуємо HTML-код у кодуванні UTF-8
        html = path.read_text(encoding="utf-8")

        # Отримуємо записи з HTML-сторінки
        page_records = parse_page(html, filename)

        # Додаємо записи до загального списку
        records.extend(page_records)

    # Перетворюємо список словників на DataFrame
    return pd.DataFrame(records, columns=COLUMNS)


# Функція для перевірки каталогу результатів
def check_output_dir(output_dir):
    if output_dir.exists():
        # Перевіряємо, чи шлях веде до каталогу
        if not output_dir.is_dir():
            raise ValueError(f"{output_dir}: шлях не є каталогом")

        # Не дозволяємо перезаписувати попередні результати
        if any(output_dir.iterdir()):
            raise ValueError(f"{output_dir}: каталог не порожній")


# Функція для збереження результатів
def save_results(
    output_dir,
    clean,
    rejected,
    group_summary,
    summary,
):
    # Повторно перевіряємо каталог перед записом
    check_output_dir(output_dir)

    # Створюємо каталог, якщо він відсутній
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Зберігаємо очищені записи
        clean.to_csv(
            output_dir / "clean.csv",
            index=False,
            encoding="utf-8",
            date_format="%Y-%m-%d",
            na_rep="",
        )

        # Зберігаємо відхилені записи
        rejected.to_csv(
            output_dir / "rejected.csv",
            index=False,
            encoding="utf-8",
        )

        # Зберігаємо статистику за групами
        group_summary.to_csv(
            output_dir / "group_summary.csv",
            index=False,
            encoding="utf-8",
            na_rep="",
        )

        # Зберігаємо загальний звіт у форматі JSON
        with (output_dir / "summary.json").open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                summary,
                file,
                ensure_ascii=False,
                indent=4,
                allow_nan=False,
            )

    # Якщо запис файлів не завершився
    except (OSError, ValueError, TypeError) as error:
        raise ValueError(
            f"Не вдалося зберегти всі результати. Звіт неповний: {error}"
        ) from error


# Функція для пояснення коефіцієнта кореляції
def describe_correlation(result):
    if result["status"] != "ok":
        return f"не визначено ({result['status']})"

    r = result["r"]

    if abs(r) < 0.3:
        description = "слабкий лінійний зв'язок"

    elif abs(r) < 0.7:
        description = "помірний лінійний зв'язок"

    else:
        description = "сильний лінійний зв'язок"

    if r > 0:
        direction = "додатний"
    elif r < 0:
        direction = "від'ємний"
    else:
        direction = "без вираженого напряму"

    return f"r = {r:.4f}, {description}, {direction}"


# Функція для виведення предметного висновку
def print_conclusion(group_summary, summary):
    # Визначаємо найбільшу кількість записів за порогом
    max_count = group_summary["above_count"].max()

    # Знаходимо всі групи, які мають цей показник
    groups = group_summary.loc[
        group_summary["above_count"] == max_count,
        "group",
    ].tolist()

    print("\nПредметний висновок:")

    print(
        f"Найбільша кількість оголошень "
        f"з орендною платою від {THRESHOLD} грн: "
        f"{', '.join(groups)} ({max_count} записів)."
    )

    overall = summary["correlation"]["overall"]

    print(
        f"Загальна кореляція площі та орендної плати: {describe_correlation(overall)}."
    )

    # Знаходимо одну групу з визначеною кореляцією
    for group, result in summary["correlation"]["by_group"].items():
        if result["status"] == "ok":
            print(f"Кореляція у {group}: {describe_correlation(result)}.")
            break

    # Пояснюємо обмеження отриманих результатів
    print(
        "Кореляція характеризує лінійний зв'язок, "
        "але не доводить причинно-наслідкової залежності."
    )


# Головна функція програми
def main():
    args = parse_args()

    try:
        # Перевіряємо номер індивідуального варіанта
        if VARIANT_NUMBER != 2:
            raise ValueError("Програма реалізована для варіанта 2")

        # Перевіряємо каталог результатів
        check_output_dir(args.output_dir)

        # Завдання 1: парсинг HTML
        raw = read_records(args.input_dir)

        # Завдання 2: очищення даних
        clean, rejected, quality = clean_records(raw)

        # Якщо придатних записів немає
        if clean.empty:
            raise ValueError("Після очищення не залишилося придатних записів")

        # Завдання 3: статистика за групами
        group_summary = build_group_summary(
            clean,
            THRESHOLD,
        )

        # Завдання 3 та 4: загальна статистика і кореляція
        summary = build_summary(
            clean,
            quality,
            VARIANT_NUMBER,
            THRESHOLD,
        )

        # Завдання 5: збереження результатів
        save_results(
            args.output_dir,
            clean,
            rejected,
            group_summary,
            summary,
        )

        # Виводимо показники якості в термінал
        print("Показники якості даних:")

        for key, value in quality.items():
            print(f"{key}: {value}")

        print("\nСтатистика за групами:")
        print(group_summary.to_string(index=False))

        # Виводимо висновок щодо оренди житла
        print_conclusion(group_summary, summary)

        print(f"\nРезультати успішно збережено: {args.output_dir}")

        return 0

    # Обробляємо помилки без виведення traceback
    except (OSError, UnicodeError, ValueError) as error:
        print(
            f"Помилка: {error}",
            file=sys.stderr,
        )

        return 1


# Запускаємо програму лише при прямому запуску модуля
if __name__ == "__main__":
    sys.exit(main())
