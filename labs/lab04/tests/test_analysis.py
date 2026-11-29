import json
from pathlib import Path

import pytest

from labs.lab04.analysis import build_report, extract_record

SAMPLE_PATH = Path("labs/lab04/data/nvd_sample.json")
CVE_ID = "CVE-2099-10001"


# Ця функція читає наш локальний JSON і повертає словник Python.
# Використовую її в тестах, щоб кожен раз не писати однаковий код.
# При кожному виклику файл читається заново, тому зміни одного тесту
# не будуть впливати на інші тести.
def get_sample_record():
    with SAMPLE_PATH.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    return extract_record(payload, CVE_ID)


# Декоратор запускає одну тестову функцію тричі.
# Кожного разу підставляє нові значення score та expected.
# Перевіряю оцінку нижче порога, на порозі та вище порога.
@pytest.mark.parametrize(
    "score, expected",
    [
        (7.9, "other"),
        (8.0, "review"),
        (8.1, "review"),
    ],
)
def test_cvss_threshold(score, expected):
    # Отримую запис CVE і міняю baseScore на значення з декоратора.
    # Сам JSON-файл при цьому не змінюється.
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"][0]["cvssData"]["baseScore"] = score

    # Передаю змінений запис у нашу функцію аналізу.
    # Потім порівнюю отриманий decision з очікуваним.
    report = build_report(record, CVE_ID, 2)
    assert report["decision"] == expected


# Декоратор запускає тест двічі з LOW та HIGH.
# Оцінка CVSS залишається 9.8, міняється тільки attackComplexity.
@pytest.mark.parametrize(
    "complexity, expected",
    [
        ("LOW", "review"),
        ("HIGH", "other"),
    ],
)
def test_attack_complexity(complexity, expected):
    record = get_sample_record()

    # Проходжу по вкладених словниках і міняю attackComplexity.
    record["metrics"]["cvssMetricV31"][0]["cvssData"]["attackComplexity"] = complexity

    report = build_report(record, CVE_ID, 2)

    # Перевіряю чи правило мого варіанта спрацювало правильно.
    assert report["decision"] == expected


# Тут перевіряю що буде, якщо attackComplexity має неправильне
# значення MEDIUM. У CVSS v3.1 допустимі тільки LOW та HIGH.
# Тому наша функція повинна згенерувати ValueError.
def test_invalid_attack_complexity():
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"][0]["cvssData"]["attackComplexity"] = "MEDIUM"

    # pytest.raises перевіряє чи виникне саме ValueError.
    # Якщо виникне, тест пройде. Якщо ні, тест провалиться.
    with pytest.raises(ValueError):
        build_report(record, CVE_ID, 2)


# Перевіряю ситуацію коли список vulnerabilities порожній.
# extract_record поверне None, а build_report сформує not_found.
def test_not_found():
    payload = {"vulnerabilities": []}

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, 2)

    assert record is None
    assert report["decision"] == "not_found"
    assert report["score"] is None
    assert report["observed"] is None


# Перевіряю запис зі статусом Rejected.
# Програма повинна зберегти статус і опис, але не аналізувати CVSS.
def test_rejected():
    record = get_sample_record()
    record["vulnStatus"] = "Rejected"

    report = build_report(record, CVE_ID, 2)

    assert report["decision"] == "rejected"
    assert report["vuln_status"] == "Rejected"
    assert report["description"] == "Synthetic vulnerability for offline API testing."
    assert report["score"] is None
    assert report["observed"] is None


# Перевіряю ситуацію коли статус vulnStatus відсутній.
# Даних недостатньо, тому очікую insufficient_data.
def test_missing_status():
    record = get_sample_record()
    record.pop("vulnStatus")

    report = build_report(record, CVE_ID, 2)

    assert report["decision"] == "insufficient_data"
    assert report["vuln_status"] is None


# Перевіряю ситуацію коли в записі немає metrics.
# Без CVSS v3.1 неможливо застосувати правило мого варіанта.
def test_missing_metrics():
    record = get_sample_record()
    record.pop("metrics")

    report = build_report(record, CVE_ID, 2)

    assert report["decision"] == "insufficient_data"
    assert report["score"] is None


# Перевіряю коли список оцінок CVSS v3.1 порожній.
# Це не помилка структури, просто немає оцінки.
def test_empty_cvss_metrics():
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"] = []

    report = build_report(record, CVE_ID, 2)

    assert report["decision"] == "insufficient_data"


# Перевіряю коли потрібне для мого варіанта поле відсутнє.
# attackComplexity немає, тому очікую insufficient_data.
def test_missing_attack_complexity():
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"][0]["cvssData"].pop("attackComplexity")

    report = build_report(record, CVE_ID, 2)

    assert report["decision"] == "insufficient_data"
    assert report["observed"] is None


# Тут перевіряю неправильні оцінки CVSS.
# Декоратор підставляє різні значення, які не повинні
# проходити перевірку baseScore.
@pytest.mark.parametrize(
    "invalid_score",
    [
        -1,
        11,
        True,
        "9.8",
        None,
        float("nan"),
        float("inf"),
    ],
)
def test_invalid_cvss_score(invalid_score):
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"][0]["cvssData"]["baseScore"] = invalid_score

    # Для кожного неправильного значення очікую ValueError.
    with pytest.raises(ValueError):
        build_report(record, CVE_ID, 2)


# Декоратор передає різні неправильні структури відповіді.
# Перевіряю що extract_record не приймає неправильний payload.
@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"vulnerabilities": None},
        {"vulnerabilities": {}},
        {"vulnerabilities": [1]},
        {"vulnerabilities": [{}, {}]},
        {"vulnerabilities": [{"cve": "invalid"}]},
        {"vulnerabilities": [{"cve": {"id": "CVE-2021-44228"}}]},
    ],
)
def test_invalid_response_structure(payload):
    with pytest.raises(ValueError):
        extract_record(payload, CVE_ID)


# Перевіряю що буде коли cvssData присутнє,
# але замість словника там неправильний тип.
def test_invalid_cvss_data():
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"][0]["cvssData"] = "invalid"

    with pytest.raises(ValueError):
        build_report(record, CVE_ID, 2)


# Перевіряю неправильну версію CVSS.
# За методичкою аналізуємо тільки версію 3.1.
def test_invalid_cvss_version():
    record = get_sample_record()
    record["metrics"]["cvssMetricV31"][0]["cvssData"]["version"] = "4.0"

    with pytest.raises(ValueError):
        build_report(record, CVE_ID, 2)


# Тут перевіряю вибір оцінки Primary.
# Спочатку створюю Secondary з оцінкою 7.0,
# а після нього Primary з оцінкою 9.8.
# Програма повинна вибрати Primary, хоча він другий у списку.
def test_primary_preferred_over_secondary():
    record = get_sample_record()

    primary = record["metrics"]["cvssMetricV31"][0]

    secondary = {
        **primary,
        "type": "Secondary",
        "cvssData": {
            **primary["cvssData"],
            "baseScore": 7.0,
            "attackComplexity": "HIGH",
        },
    }

    record["metrics"]["cvssMetricV31"] = [secondary, primary]

    report = build_report(record, CVE_ID, 2)

    assert report["score"] == 9.8
    assert report["observed"] == "LOW"
    assert report["decision"] == "review"


# Перевіряю що програма робить коли Primary взагалі немає.
# За методичкою вона повинна взяти першу оцінку зі списку.
def test_first_metric_when_no_primary():
    record = get_sample_record()

    metric = record["metrics"]["cvssMetricV31"][0]
    metric["type"] = "Secondary"

    report = build_report(record, CVE_ID, 2)

    assert report["score"] == 9.8
    assert report["decision"] == "review"
