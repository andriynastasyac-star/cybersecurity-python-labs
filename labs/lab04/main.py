import argparse
import json
import re
import sys
from pathlib import Path

import requests

from labs.lab04.analysis import build_report, extract_record
from labs.lab04.api_client import fetch_response
from shared.student import VARIANT_NUMBER


def load_response(path):
    """бере шлях джсон файлу який повернув сервер NVD, відкриває його в режимі читання і записує у file
    ми отримуємо пайтон словник"""
    with Path(path).open("r", encoding="utf-8") as file:
        return json.load(file)


def main(argv=None):
    """ArgumentParser створює об'єкт parser куди будуть записуватись проситане значення CVE
    add_argument оголошує агрументи які підтримує наша програма(які потім можна вводити в
    терміналі), input необов'язковий, так як програма може брати CVE з інтернету
    а не з локального json, а --cve обов'язковий(required=True) і означає що користувач
    обов'язково повинен передати код CVE
    потім перевіряємо чи формат вказаного CVE відповідає виразу з методички за допомогою fullmatch() -
    чи весь рядок повністю відповідає прикладу
    Якщо --input присутній тоді програма  звертається до локального json-файлу, якщо --input немає
    тоді програма виконує fetch_response(args.cve)"""
    parser = argparse.ArgumentParser(description="NVD CVE analysis tool")

    parser.add_argument(
        "--cve",
        required=True,
        help="CVE identifier",
    )

    parser.add_argument(
        "--input",
        help="Path to local JSON file",
    )

    args = parser.parse_args(argv)
    if not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,}", args.cve):
        parser.error("Invalid CVE identifier")

    if type(VARIANT_NUMBER) is not int or not 1 <= VARIANT_NUMBER <= 15:
        parser.error("Invalid variant number")

    try:
        if args.input:
            data = load_response(args.input)  # читаємо з локального json
        else:
            data = fetch_response(args.cve)  # якщо не інпут то звертаємось до NVD

        record = extract_record(data, args.cve)
        report = build_report(record, args.cve, VARIANT_NUMBER)

    except (requests.exceptions.RequestException, ValueError, OSError) as error:
        print(f"Error: {type(error).__name__}", file=sys.stderr)
        return 1  # якщо функція повертає 1, то це помилка виконання

    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
