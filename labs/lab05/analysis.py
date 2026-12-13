import math
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

# Назви стовпців первинної таблиці
COLUMNS = [
    "source_file",
    "card_index",
    "record_id",
    "observed_at",
    "group",
    "x",
    "y",
]

# Допустимі назви груп
VALID_GROUPS = {
    "group-1",
    "group-2",
    "group-3",
    "group-4",
}

# Допустимі позначення пропущених значень
MISSING_VALUES = {"", "—"}


# ==================== ЗАВДАННЯ 2 ====================


# Функція для перевірки правильності дати
def valid_date(value):
    try:
        parsed = date.fromisoformat(value)

        # Перевіряємо відповідність формату YYYY-MM-DD
        return parsed.isoformat() == value

    except ValueError:
        return False


# Функція для перевірки числового значення
def valid_number(value):
    return pd.notna(value) and math.isfinite(value) and value >= 0


# Функція для очищення первинної таблиці
def clean_records(raw):
    raw = raw.copy()

    # Списки придатних та відхилених записів
    accepted = []
    rejected = []

    # Перетворюємо текстові значення x на числа
    x_values = pd.to_numeric(
        raw["x"].str.strip().str.replace(",", ".", regex=False),
        errors="coerce",
    )

    # Перетворюємо текстові значення y на числа
    y_values = pd.to_numeric(
        raw["y"].str.strip().str.replace(",", ".", regex=False),
        errors="coerce",
    )

    # Перебираємо всі записи первинної таблиці
    for position, record in enumerate(raw.to_dict("records")):
        reason = None

        record_id = record["record_id"].strip()
        observed_at = record["observed_at"].strip()
        group = record["group"].strip()

        x = x_values.iloc[position]
        y = y_values.iloc[position]

        # Перевіряємо пропуск за первинним текстом
        missing_y = record["y"].strip() in MISSING_VALUES

        # Перевіряємо обов'язкові поля
        if not record_id:
            reason = "missing_record_id"

        elif not valid_date(observed_at):
            reason = "invalid_observed_at"

        elif group not in VALID_GROUPS:
            reason = "invalid_group"

        elif not valid_number(x):
            reason = "invalid_x"

        elif not missing_y and not valid_number(y):
            reason = "invalid_y"

        # Якщо знайдено помилку, відхиляємо запис
        if reason is not None:
            rejected.append(
                {
                    **record,
                    "reason": reason,
                }
            )

            continue

        # Зберігаємо очищений запис
        accepted.append(
            {
                **record,
                "record_id": record_id,
                "observed_at": observed_at,
                "group": group,
                "x": float(x),
                "y": np.nan if missing_y else float(y),
            }
        )

    # Створюємо таблиці з отриманих записів
    clean = pd.DataFrame(
        accepted,
        columns=COLUMNS,
    )

    rejected_df = pd.DataFrame(
        rejected,
        columns=[*COLUMNS, "reason"],
    )

    # Видаляємо дублікати за ідентифікатором
    # Залишаємо першу придатну появу запису
    before_duplicates = len(clean)

    clean = clean.drop_duplicates(
        subset=["record_id"],
        keep="first",
    ).reset_index(drop=True)

    duplicate_count = before_duplicates - len(clean)

    # Встановлюємо числовий тип стовпців
    clean["x"] = clean["x"].astype(float)
    clean["y"] = clean["y"].astype(float)

    # Перетворюємо текстові дати на дати
    clean["observed_at"] = pd.to_datetime(
        clean["observed_at"],
        format="%Y-%m-%d",
    )

    # Формуємо показники якості даних
    quality = {
        "raw_count": len(raw),
        "rejected_count": len(rejected_df),
        "duplicate_count": duplicate_count,
        "clean_count": len(clean),
        "missing_y_count": int(clean["y"].isna().sum()),
    }

    # Перевіряємо рівність кількості записів
    if quality["raw_count"] != (
        quality["rejected_count"] + quality["duplicate_count"] + quality["clean_count"]
    ):
        raise ValueError("Порушено рівність кількості записів")

    return clean, rejected_df, quality


# ==================== ЗАВДАННЯ 3 ====================


# Функція для обчислення показників кожної групи
def build_group_summary(clean, threshold):
    summary = (
        clean.groupby("group")
        .agg(
            # Загальна кількість записів
            rows=("y", "size"),
            # Кількість відомих значень
            known_y=("y", "count"),
            # Кількість пропущених значень
            missing_y=("y", lambda y: y.isna().sum()),
            # Середнє значення
            mean_y=("y", "mean"),
            # Медіанне значення
            median_y=("y", "median"),
            # Кількість значень, що досягли порога
            above_count=(
                "y",
                lambda y: (y.dropna() >= threshold).sum(),
            ),
        )
        .reset_index()
        .sort_values("group")
        .reset_index(drop=True)
    )

    return summary


# Функція для обчислення статистики за допомогою NumPy
def calculate_numpy_summary(clean):
    # Видаляємо пропуски та створюємо масив NumPy
    values = clean["y"].dropna().to_numpy(dtype=float)

    # Якщо відомих значень немає
    if values.size == 0:
        return {
            "mean_y": None,
            "std_y": None,
        }

    # Перевіряємо, чи всі числа скінченні
    if not np.isfinite(values).all():
        raise ValueError("Масив містить нескінченні значення")

    # Обчислюємо середнє та стандартне відхилення
    with np.errstate(over="ignore", invalid="ignore"):
        mean_y = float(np.mean(values))
        std_y = float(np.std(values, ddof=0))

    # Перевіряємо правильність результатів
    if not math.isfinite(mean_y):
        raise ValueError("Не вдалося обчислити середнє значення")

    if not math.isfinite(std_y):
        raise ValueError("Не вдалося обчислити стандартне відхилення")

    return {
        "mean_y": mean_y,
        "std_y": std_y,
    }


# ==================== ЗАВДАННЯ 4 ====================


# Функція для обчислення кореляції Пірсона
def calculate_correlation(data):
    # Залишаємо лише повні пари x та y
    pairs = data[["x", "y"]].dropna()

    pair_count = len(pairs)

    # Для кореляції потрібно щонайменше три пари
    if pair_count < 3:
        return {
            "pairs": pair_count,
            "r": None,
            "status": "insufficient_data",
        }

    # Перевіряємо, чи не є один зі стовпців сталим
    if pairs["x"].nunique() == 1 or pairs["y"].nunique() == 1:
        return {
            "pairs": pair_count,
            "r": None,
            "status": "constant_input",
        }

    # Перетворюємо стовпці на числові масиви
    x = pairs["x"].to_numpy(dtype=float)
    y = pairs["y"].to_numpy(dtype=float)

    # Обчислюємо коефіцієнт кореляції Пірсона
    result = pearsonr(x, y)

    r = float(result.statistic)

    # Перевіряємо отриманий коефіцієнт
    if not math.isfinite(r):
        raise ValueError("Не вдалося обчислити кореляцію Пірсона")

    return {
        "pairs": pair_count,
        "r": r,
        "status": "ok",
    }


# Функція для обчислення загальної та групової кореляції
def build_correlation_summary(clean):
    # Обчислюємо кореляцію для всього набору
    overall = calculate_correlation(clean)

    by_group = {}

    # Обчислюємо кореляцію окремо для кожної групи
    for group, data in clean.groupby("group"):
        by_group[group] = calculate_correlation(data)

    return {
        "overall": overall,
        "by_group": by_group,
    }


# Функція для формування загального звіту
def build_summary(clean, quality, variant, threshold):
    return {
        "variant": variant,
        "threshold": threshold,
        "quality": quality,
        "numpy_summary": calculate_numpy_summary(clean),
        "correlation": build_correlation_summary(clean),
    }
