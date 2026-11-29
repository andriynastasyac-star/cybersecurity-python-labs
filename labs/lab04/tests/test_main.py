import json

import pytest
import requests

from labs.lab04 import main as main_module

CVE_ID = "CVE-2099-10001"
SAMPLE_PATH = "labs/lab04/data/nvd_sample.json"


# Перевіряю успішний локальний запуск програми.
# Передаю --cve і --input так само, як робив би це в терміналі.
# capsys перехоплює текст, який програма виводить у stdout і stderr.
def test_local_success(capsys):
    result = main_module.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            SAMPLE_PATH,
        ]
    )

    output = capsys.readouterr()

    # Якщо все правильно, main повинна повернути 0.
    # У stderr не повинно бути повідомлень про помилки.
    assert result == 0
    assert output.err == ""

    # Програма виводить JSON як рядок.
    # json.loads перетворює його назад на словник Python.
    report = json.loads(output.out)

    assert report["cve_id"] == CVE_ID
    assert report["variant"] == 2
    assert report["score"] == 9.8
    assert report["observed"] == "LOW"
    assert report["decision"] == "review"

    # Перевіряю, що stdout містить тільки JSON.
    assert output.out == json.dumps(report, ensure_ascii=False) + "\n"


# Перевіряю, що при використанні --input програма
# не викликає fetch_response і не звертається до NVD.
# monkeypatch підміняє функцію отримання даних з API.
def test_local_mode_without_network(monkeypatch, capsys):
    def fake_fetch(cve_id):
        raise AssertionError("Network request is not allowed")

    monkeypatch.setattr(main_module, "fetch_response", fake_fetch)

    result = main_module.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            SAMPLE_PATH,
        ]
    )

    output = capsys.readouterr()

    # Якщо програма випадково викличе fake_fetch,
    # виникне AssertionError і тест провалиться.
    assert result == 0
    assert json.loads(output.out)["decision"] == "review"


# Декоратор запускає тест із різними неправильними CVE ID.
# Кожного разу argparse повинен завершити програму з кодом 2.
@pytest.mark.parametrize(
    "invalid_cve",
    [
        "CVE-2021-123",
        "cve-2021-44228",
        "CVE-2021-44228-extra",
        "INVALID",
    ],
)
def test_invalid_cve(invalid_cve, capsys):
    with pytest.raises(SystemExit) as error:
        main_module.main(["--cve", invalid_cve])

    output = capsys.readouterr()

    assert error.value.code == 2
    assert output.out == ""
    assert "Invalid CVE identifier" in output.err


# Перевіряю, що аргумент --cve є обов'язковим.
# Якщо його не передати, argparse повинен завершити програму.
def test_missing_cve(capsys):
    with pytest.raises(SystemExit) as error:
        main_module.main([])

    output = capsys.readouterr()

    assert error.value.code == 2
    assert output.out == ""
    assert "--cve" in output.err


# Перевіряю неправильний номер варіанта.
# monkeypatch тимчасово змінює VARIANT_NUMBER у main.py.
# За методичкою допустимі лише цілі числа від 1 до 15, не bool.
@pytest.mark.parametrize("invalid_variant", [0, 16, True, "2"])
def test_invalid_variant(monkeypatch, invalid_variant, capsys):
    monkeypatch.setattr(main_module, "VARIANT_NUMBER", invalid_variant)

    with pytest.raises(SystemExit) as error:
        main_module.main(["--cve", CVE_ID])

    output = capsys.readouterr()

    assert error.value.code == 2
    assert output.out == ""
    assert "Invalid variant number" in output.err


# Перевіряю ситуацію, коли локального JSON-файлу немає.
# tmp_path створює тимчасову директорію для тесту.
# Ми вказуємо шлях до файлу, якого не існує.
def test_missing_file(tmp_path, capsys):
    missing_path = tmp_path / "missing.json"

    result = main_module.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            str(missing_path),
        ]
    )

    output = capsys.readouterr()

    # main повинна повернути 1 і вивести помилку у stderr.
    assert result == 1
    assert output.out == ""
    assert "Error:" in output.err


# Перевіряю ситуацію, коли файл існує,
# але всередині записаний неправильний JSON.
def test_invalid_json_file(tmp_path, capsys):
    invalid_path = tmp_path / "invalid.json"

    # Створюю тимчасовий файл із некоректним JSON.
    invalid_path.write_text("{invalid json", encoding="utf-8")

    result = main_module.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            str(invalid_path),
        ]
    )

    output = capsys.readouterr()

    assert result == 1
    assert output.out == ""
    assert "Error:" in output.err


# Перевіряю неправильну структуру JSON.
# Сам JSON правильний, але vulnerabilities має бути списком,
# а тут ми спеціально передаємо словник.
def test_invalid_json_structure(tmp_path, capsys):
    invalid_path = tmp_path / "invalid_structure.json"

    payload = {"vulnerabilities": {}}

    invalid_path.write_text(
        json.dumps(payload),
        encoding="utf-8",
    )

    result = main_module.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            str(invalid_path),
        ]
    )

    output = capsys.readouterr()

    assert result == 1
    assert output.out == ""
    assert "Error:" in output.err


# Перевіряю, як main реагує на помилку HTTP-клієнта.
# Підміняю fetch_response функцією, яка генерує Timeout.
# Справжніх мережевих запитів при цьому не буде.
def test_http_timeout(monkeypatch, capsys):
    def fake_fetch(cve_id):
        raise requests.exceptions.Timeout("Timeout")

    monkeypatch.setattr(main_module, "fetch_response", fake_fetch)

    result = main_module.main(["--cve", CVE_ID])

    output = capsys.readouterr()

    assert result == 1
    assert output.out == ""
    assert "Error:" in output.err


# Перевіряю, що при звичайному запуску без --input
# main викликає fetch_response і передає правильний CVE ID.
# Тут повертаю підставний payload, щоб не звертатися до NVD.
def test_api_mode(monkeypatch, capsys):
    with open(SAMPLE_PATH, "r", encoding="utf-8") as file:
        payload = json.load(file)

    received_cve = []

    def fake_fetch(cve_id):
        received_cve.append(cve_id)
        return payload

    monkeypatch.setattr(main_module, "fetch_response", fake_fetch)

    result = main_module.main(["--cve", CVE_ID])

    output = capsys.readouterr()

    assert result == 0
    assert received_cve == [CVE_ID]
    assert json.loads(output.out)["decision"] == "review"
