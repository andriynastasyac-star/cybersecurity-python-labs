
# Лабораторна робота №4

## Тема
Інтеграція із зовнішніми Web API та автоматизоване тестування Python-коду.

## Мета
Навчитися отримувати інформацію про CVE-вразливості через NVD API,
перевіряти отримані дані, обробляти помилки та виконувати
автоматизоване тестування Python-коду за допомогою pytest.

## Варіант
Варіант №2.

Правило відбору:
- threshold: 8.0
- field: attackComplexity
- expected: LOW

Якщо оцінка CVSS v3.1 не менша за 8.0 і attackComplexity
дорівнює LOW, програма встановлює decision = "review".

## Використані бібліотеки
- requests - виконання HTTP-запитів.
- pytest - автоматизоване тестування.
- ruff - перевірка стилю коду.

## Встановлення залежностей

Команди виконуються з кореня репозиторію
cybersecurity-python-labs в активованому віртуальному середовищі.

```powershell
python -m pip install -r requirements.txt
```

## Запуск програми

### Локальний режим

```powershell
python -m labs.lab04.main --cve CVE-2099-10001 --input labs/lab04/data/nvd_sample.json
```

Програма читає локальний JSON-файл без звернення до NVD API.

### Режим NVD API

```powershell
python -m labs.lab04.main --cve CVE-2021-44228
```

Програма виконує HTTP GET-запит до NVD API.

API-ключ необов'язковий. Якщо він заданий у змінній
середовища NVD_API_KEY, програма передає його через заголовок apiKey.

## Формат звіту

Програма формує JSON-звіт із такими полями:

- cve_id
- variant
- description
- vuln_status
- cvss_version
- score
- score_source
- vector
- rule
- observed
- decision

Можливі значення decision:
not_found, rejected, insufficient_data, review, other.

## Автоматизоване тестування

Для запуску всіх тестів:

```powershell
python -m pytest labs/lab04/tests -q
```

Результат перевірки: 59 passed.

Тести перевіряють аналіз CVSS, HTTP-клієнт,
роботу командного інтерфейсу та обробку помилок.

Справжні мережеві запити під час тестування заборонені.
Для підміни залежностей використовуються monkeypatch і Mock.

## Перевірка стилю

```powershell
python -m ruff check labs/lab04
python -m ruff format --check labs/lab04
```

## Git

Перед створенням коміту перевірити зміни:

```powershell
git status
git diff --cached
```

Після перевірки додати файли лабораторної до Git,
створити коміт і завантажити його на GitHub.
```
