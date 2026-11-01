# Лабораторна робота №2

## Варіант
Варіант 2.

## Завдання 1
Реалізовано об'єктно-орієнтовану модель користувача, адміністратора, сесії та журналу аудиту.

Основні класи:
- `User`
- `Admin`
- `Session`
- `AuditRecord`
- `AuditLog`
- `UserAccount`

Для захисту паролів використовується PBKDF2 з випадковою сіллю.

Запуск:

`python -m labs.lab02.main`

## Завдання 2
Реалізовано File Integrity Monitor для контролю змін у файлах і каталогах.

Програма:
- рекурсивно сканує директорію;
- обчислює SHA-256 для кожного файлу;
- створює еталонний файл `baseline.json`;
- визначає змінені, створені та видалені файли;
- записує критичні події у лог.

Створення еталону:

`python -m labs.lab02.task2 --dir labs/lab02/data --baseline labs/lab02/data/baseline.json --mode generate`

Перевірка:

`python -m labs.lab02.task2 --dir labs/lab02/data --baseline labs/lab02/data/baseline.json --mode check --log-file labs/lab02/data/fim_audit.log`

## Параметри CLI
- `--dir` - директорія для перевірки;
- `--baseline` - шлях до файлу `baseline.json`;
- `--mode` - режим `generate` або `check`;
- `--log-file` - файл для запису попереджень.

## Перевірка коду
Код перевірено за допомогою Ruff:

`ruff check .`

`ruff format --check .`