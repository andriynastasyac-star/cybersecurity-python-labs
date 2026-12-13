from bs4 import BeautifulSoup


# Функція для отримання тексту з HTML-елемента
def get_text(card, selector):
    element = card.select_one(selector)

    # Якщо елемент відсутній, повертаємо порожній рядок
    if element is None:
        return ""

    return element.get_text(strip=True)


# Функція для перетворення HTML-сторінки на список записів
def parse_page(html, source_file):
    # Перетворюємо HTML на дерево елементів
    soup = BeautifulSoup(html, "html.parser")

    # Знаходимо основний контейнер із картками
    container = soup.select_one("main#measurements")

    if container is None:
        raise ValueError(f"{source_file}: контейнер measurements не знайдено")

    # Знаходимо всі картки всередині контейнера
    cards = container.select("article.measurement")

    if not cards:
        raise ValueError(f"{source_file}: картки не знайдено")

    records = []

    # Перебираємо всі картки, починаючи нумерацію з 1
    for card_index, card in enumerate(cards, start=1):
        time_element = card.select_one("time")

        # Отримуємо дату з атрибута datetime
        observed_at = (
            time_element.get("datetime", "").strip() if time_element is not None else ""
        )

        # Формуємо словник з даними однієї картки
        record = {
            "source_file": source_file,
            "card_index": card_index,
            "record_id": card.get("data-id", "").strip(),
            "observed_at": observed_at,
            "group": get_text(card, ".group"),
            "x": get_text(card, ".x"),
            "y": get_text(card, ".y"),
        }

        records.append(record)

    return records
