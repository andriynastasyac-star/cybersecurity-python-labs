"""у файлі реалізовано дві функції
extract_record(payload, cve_id) -
Перевіряє структуру відповіді отриманої з локайльного JSON або з NVD, та знаходить потрібний запис CVE
build_report(record, cve_id, variant) -
Аналізує запис, застосовує правило мого варіанта та формує JSON-звіт"""

import math


def extract_record(payload, cve_id):
    """Перевіряє структуру відповіді NVD і повертає запис CVE."""

    if not isinstance(payload, dict):  # перевіряє чи payload є словником
        raise ValueError("Invalid response structure")  # noqa: TRY004

    vulnerabilities = payload.get(
        "vulnerabilities"
    )  # отримую значення за ключем vulnerabil..

    if not isinstance(vulnerabilities, list):  # перевірка чи є списком
        raise ValueError("Invalid vulnerabilities structure")  # noqa: TRY004

    if len(vulnerabilities) > 1:  # має бути 1 або нуль записів за методичкою
        raise ValueError("Unexpected number of vulnerabilities")

    if not vulnerabilities:  # якщо запису не існує то повернеться None
        return None

    item = vulnerabilities[
        0
    ]  # якщо всі перевірки успішні, береться перший елемент списку і записується в item

    if not isinstance(item, dict):
        raise ValueError("Invalid vulnerability item")  # noqa: TRY004

    record = item.get("cve")  # словник cve зі словника vulnerabilities

    if not isinstance(record, dict):
        raise ValueError("Invalid CVE record")  # noqa: TRY004

    if (
        record.get("id") != cve_id
    ):  # якщо сервер повернув іншу CVE - помиклка бо айді не співпадають
        raise ValueError("CVE identifier mismatch")
    # в решті випадків поверне одну або декілька ValueError, що буде означати що структура неправильна

    return record  # якщо всі перевіки успішні, то функція повертає record з даними CVE


def build_report(record, cve_id, variant):
    """Формує звіт про CVE відповідно до правила мого варіанта(score >= 8.0 і attackComplexity == "LOW")."""

    rule = {
        "threshold": 8.0,
        "field": "attackComplexity",
        "expected": "LOW",
    }

    report = {  # словник містить усі поля майбутнього звіту
        "cve_id": cve_id,
        "variant": variant,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": rule,
        "observed": None,
        "decision": None,
    }

    if record is None:  # стан not_found
        report["decision"] = "not_found"
        return report

    status = record.get("vulnStatus")  # отримую зі словника vulnStatus
    if status is not None and not isinstance(status, str):
        raise ValueError("Invalid vulnerability status")

    report["vuln_status"] = status

    descriptions = record.get(
        "descriptions"
    )  # отримується descriptions зі словника і перевірка чи отримане значення список, і чи в цьому списку всі елементи словники

    if not isinstance(descriptions, list):
        raise ValueError("Invalid descriptions structure")  # noqa: TRY004

    for description in descriptions:
        if not isinstance(description, dict):
            raise ValueError("Invalid description item")  # noqa: TRY004

        lang = description.get(
            "lang"
        )  # проходжусь по кожному словнику і отримую мову і опис
        value = description.get("value")

        if lang == "en" and value:
            report["description"] = value
            break

        if not isinstance(lang, str) or not isinstance(
            value, str
        ):  # так само перевіряє на тип, і генерує помилку
            raise ValueError("Invalid description fields")  # noqa: TRY004

    if status == "Rejected":  # обробка статусу Rejected, записує в decision
        report["decision"] = "rejected"
        return report

    metrics = record.get("metrics")
    if metrics is not None and not isinstance(metrics, dict):
        raise ValueError("Invalid metrics structure")

    cvss_metrics = None
    if metrics is not None:
        cvss_metrics = metrics.get("cvssMetricV31")

    if cvss_metrics is not None and not isinstance(cvss_metrics, list):
        raise ValueError("Invalid CVSS metrics structure")

    selected_metric = None
    if cvss_metrics:
        for metric in cvss_metrics:
            if not isinstance(metric, dict):
                raise ValueError("Invalid CVSS metric")  # noqa: TRY004

        for metric in cvss_metrics:
            if metric.get("type") == "Primary":
                selected_metric = metric
                break

        if selected_metric is None:
            selected_metric = cvss_metrics[0]

    if selected_metric is None:
        report["decision"] = "insufficient_data"
        return report
    # в наступному фрагменті коду все просто, перевіряю всі

    cvss_data = selected_metric.get("cvssData")

    if not isinstance(cvss_data, dict):
        raise ValueError("Invalid CVSS data")  # noqa: TRY004

    score = cvss_data.get("baseScore")

    if (
        type(score) not in (int, float)
        or not math.isfinite(score)
        or not 0 <= score <= 10
    ):
        raise ValueError("Invalid CVSS score")

    observed = cvss_data.get("attackComplexity")

    if observed is not None and observed not in ("LOW", "HIGH"):
        raise ValueError("Invalid attack complexity")

    version = cvss_data.get("version")
    vector = cvss_data.get("vectorString")
    source = selected_metric.get("source")

    if version is not None and (not isinstance(version, str) or version != "3.1"):
        raise ValueError("Invalid CVSS version")

    if vector is not None and (not isinstance(vector, str) or not vector):
        raise ValueError("Invalid CVSS vector")

    if source is not None and (not isinstance(source, str) or not source):
        raise ValueError("Invalid CVSS source")

    report["cvss_version"] = version
    report["score"] = score
    report["score_source"] = source
    report["vector"] = vector
    report["observed"] = observed

    # тут визначаю decision, перевіряю чи є  всі дані в першому if, далі перевіряю правило з варіка
    if status is None or observed is None:
        report["decision"] = "insufficient_data"

    elif score >= rule["threshold"] and observed == rule["expected"]:
        report["decision"] = "review"

    else:
        report["decision"] = "other"

    return report
