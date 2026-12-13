import pandas as pd
import pytest

from labs.lab05.analysis import (
    build_group_summary,
    build_summary,
    calculate_correlation,
    clean_records,
)
from labs.lab05.parsing import parse_page


# Функція для створення тестового первинного запису
def make_record(record_id, x, y, card_index=1):
    return {
        "source_file": "page_1.html",
        "card_index": card_index,
        "record_id": record_id,
        "observed_at": "2026-10-19",
        "group": "group-1",
        "x": x,
        "y": y,
    }


# Тест перевірки парсингу HTML
def test_parse_page():
    html = """
    <article class="measurement" data-id="outside">
        <span class="x">999</span>
    </article>

    <main id="measurements">
        <article class="measurement" data-id="V02-001">
            <time datetime="2026-10-19"></time>
            <span class="group">group-1</span>
            <span class="x">45,5</span>
            <span class="y">20000</span>
        </article>
    </main>
    """

    records = parse_page(html, "page_1.html")

    # Перевіряємо, що зовнішня картка проігнорована
    assert len(records) == 1

    # Перевіряємо отримані поля
    assert records[0] == {
        "source_file": "page_1.html",
        "card_index": 1,
        "record_id": "V02-001",
        "observed_at": "2026-10-19",
        "group": "group-1",
        "x": "45,5",
        "y": "20000",
    }


# Тест перевірки очищення даних
def test_clean_records():
    raw = pd.DataFrame(
        [
            make_record("A", "45,5", "20000", 1),
            make_record("B", "50", "", 2),
            make_record("C", "60", "abc", 3),
        ]
    )

    clean, rejected, quality = clean_records(raw)

    # Перевіряємо кількість записів
    assert len(clean) == 2
    assert len(rejected) == 1

    # Перевіряємо перетворення десяткової коми
    assert clean.iloc[0]["x"] == pytest.approx(45.5)

    # Перевіряємо збереження пропущеного значення
    assert pd.isna(clean.iloc[1]["y"])

    # Перевіряємо причину відхилення запису
    assert rejected.iloc[0]["reason"] == "invalid_y"

    # Перевіряємо показники якості
    assert quality == {
        "raw_count": 3,
        "rejected_count": 1,
        "duplicate_count": 0,
        "clean_count": 2,
        "missing_y_count": 1,
    }


# Тест перевірки видалення дублікатів
def test_duplicate_records():
    raw = pd.DataFrame(
        [
            make_record("A", "abc", "10000", 1),
            make_record("A", "45", "20000", 2),
            make_record("A", "60", "30000", 3),
        ]
    )

    clean, rejected, quality = clean_records(raw)

    # Перевіряємо кількість записів після очищення
    assert len(clean) == 1
    assert len(rejected) == 1

    # Перевіряємо збереження першої придатної появи
    assert clean.iloc[0]["x"] == 45
    assert clean.iloc[0]["y"] == 20000
    assert clean.iloc[0]["card_index"] == 2

    # Перевіряємо кількість видалених дублікатів
    assert quality["duplicate_count"] == 1


# Тест контрольного прикладу з методички
def test_control_example():
    raw = pd.DataFrame(
        [
            make_record("A", "1", "10", 1),
            make_record("B", "2", "", 2),
            make_record("C", "3", "30", 3),
        ]
    )

    clean, rejected, quality = clean_records(raw)

    # Для контрольного прикладу використовуємо поріг 30
    group_summary = build_group_summary(clean, 30)

    summary = build_summary(
        clean,
        quality,
        variant=2,
        threshold=30,
    )

    group = group_summary.iloc[0]

    # Перевіряємо групові показники
    assert len(rejected) == 0
    assert group["rows"] == 3
    assert group["known_y"] == 2
    assert group["missing_y"] == 1
    assert group["mean_y"] == pytest.approx(20.0)
    assert group["median_y"] == pytest.approx(20.0)
    assert group["above_count"] == 1

    # Перевіряємо результати NumPy
    assert summary["numpy_summary"]["mean_y"] == (pytest.approx(20.0))

    assert summary["numpy_summary"]["std_y"] == (pytest.approx(10.0))

    # Перевіряємо статус кореляції
    expected = {
        "pairs": 2,
        "r": None,
        "status": "insufficient_data",
    }

    assert summary["correlation"]["overall"] == expected

    assert summary["correlation"]["by_group"]["group-1"] == expected


# Тест перевірки від'ємної кореляції
def test_negative_correlation():
    data = pd.DataFrame(
        {
            "x": [1, 2, 3],
            "y": [3, 2, 1],
        }
    )

    result = calculate_correlation(data)

    # Перевіряємо кількість повних пар
    assert result["pairs"] == 3

    # Перевіряємо успішність обчислення
    assert result["status"] == "ok"

    # Перевіряємо значення коефіцієнта Пірсона
    assert result["r"] == pytest.approx(-1.0)


# Тест перевірки кореляції зі сталим стовпцем
def test_constant_input():
    data = pd.DataFrame(
        {
            "x": [5, 5, 5],
            "y": [10, 20, 30],
        }
    )

    result = calculate_correlation(data)

    assert result == {
        "pairs": 3,
        "r": None,
        "status": "constant_input",
    }


# Тест перевірки відсутнього HTML-контейнера
def test_missing_container():
    html = "<html><body></body></html>"

    # Перевіряємо виникнення очікуваного винятку
    with pytest.raises(ValueError, match="контейнер"):
        parse_page(html, "page_1.html")


# Тест перевірки набору з пропущеними значеннями y
def test_all_y_missing():
    raw = pd.DataFrame(
        [
            make_record("A", "10", "", 1),
            make_record("B", "20", "", 2),
            make_record("C", "30", "", 3),
        ]
    )

    clean, rejected, quality = clean_records(raw)

    group_summary = build_group_summary(clean, 20000)

    summary = build_summary(
        clean,
        quality,
        variant=2,
        threshold=20000,
    )

    # Записи не повинні бути відхилені
    assert len(rejected) == 0
    assert len(clean) == 3

    # Перевіряємо групову статистику
    assert group_summary.iloc[0]["known_y"] == 0
    assert group_summary.iloc[0]["above_count"] == 0
    assert pd.isna(group_summary.iloc[0]["mean_y"])
    assert pd.isna(group_summary.iloc[0]["median_y"])

    # Перевіряємо загальну статистику
    assert summary["numpy_summary"] == {
        "mean_y": None,
        "std_y": None,
    }

    # Перевіряємо кореляцію
    assert summary["correlation"]["overall"] == {
        "pairs": 0,
        "r": None,
        "status": "insufficient_data",
    }
