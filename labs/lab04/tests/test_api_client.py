from unittest.mock import Mock

import pytest
import requests

from labs.lab04 import api_client

CVE_ID = "CVE-2099-10001"


# Ця функція перевіряє успішний GET-запит до NVD.
# Справжній запит не виконується, бо monkeypatch підміняє requests.get.
# Mock створює підставну HTTP-відповідь зі статусом 200.
def test_fetch_uses_expected_request(monkeypatch):
    payload = {
        "startIndex": 0,
        "totalResults": 0,
        "vulnerabilities": [],
    }

    # Створюю підставний об'єкт відповіді сервера.
    # status_code буде 200, а json() поверне наш словник.
    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.json.return_value = payload

    # Створюю підставну функцію requests.get.
    # Коли її викличуть, вона поверне response.
    fake_get = Mock(return_value=response)

    # Тимчасово замінюю справжній requests.get на fake_get.
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    # Викликаю справжню функцію fetch_response.
    # Але HTTP-запит підмінений, тому до інтернету не звертаємось.
    result = api_client.fetch_response(CVE_ID)

    # Перевіряю, чи отримав правильний JSON.
    assert result == payload

    # Перевіряю, чи GET викликався рівно один раз
    # і чи передав правильний URL, CVE, заголовки та таймаут.
    fake_get.assert_called_once_with(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": CVE_ID},
        headers={"Accept": "application/json"},
        timeout=(3.05, 10),
        allow_redirects=False,
    )

    # Перевіряю, чи наша функція викликала raise_for_status().
    response.raise_for_status.assert_called_once_with()


# Перевіряю як build_headers працює з різними API-ключами.
# Декоратор запускає тест чотири рази.
# Кожен раз підставляється нове значення ключа.
@pytest.mark.parametrize(
    "api_key, expected",
    [
        (None, None),
        ("", None),
        ("   ", None),
        (" abc123 ", "abc123"),
    ],
)
def test_build_headers(monkeypatch, api_key, expected):
    # Якщо ключа немає, видаляю змінну середовища.
    # Якщо ключ є, тимчасово встановлюю її через monkeypatch.
    if api_key is None:
        monkeypatch.delenv("NVD_API_KEY", raising=False)
    else:
        monkeypatch.setenv("NVD_API_KEY", api_key)

    # Викликаю функцію, яка формує HTTP-заголовки.
    headers = api_client.build_headers()

    # Заголовок Accept повинен бути завжди.
    assert headers["Accept"] == "application/json"

    # Якщо ключ порожній або відсутній, заголовка apiKey не буде.
    # Якщо ключ заданий, перевіряю його значення без крайніх пробілів.
    if expected is None:
        assert "apiKey" not in headers
    else:
        assert headers["apiKey"] == expected


# Перевіряю, чи fetch_response передає API-ключ у заголовку.
# Використовую вигаданий ключ, справжній не потрібен.
def test_fetch_with_api_key(monkeypatch):
    monkeypatch.setenv("NVD_API_KEY", " test-key ")

    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.json.return_value = {"vulnerabilities": []}

    fake_get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    api_client.fetch_response(CVE_ID)

    # Отримую аргументи, з якими викликали підставний GET.
    # kwargs містить іменовані аргументи, зокрема headers.
    kwargs = fake_get.call_args.kwargs

    assert kwargs["headers"] == {
        "Accept": "application/json",
        "apiKey": "test-key",
    }


# Декоратор запускає тест двічі для статусів 404 і 500.
# Перевіряю, чи наша функція передає HTTP-помилку далі.
@pytest.mark.parametrize("status_code", [404, 500])
def test_http_error(monkeypatch, status_code):
    response = Mock(spec=requests.Response)
    response.status_code = status_code

    # Імітую ситуацію, коли raise_for_status() генерує HTTPError.
    response.raise_for_status.side_effect = requests.exceptions.HTTPError("HTTP error")

    fake_get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    # Очікую HTTPError, тому тест пройде лише тоді,
    # коли fetch_response не приховає цю помилку.
    with pytest.raises(requests.exceptions.HTTPError):
        api_client.fetch_response(CVE_ID)

    response.raise_for_status.assert_called_once_with()


# Перевіряю, чи fetch_response правильно реагує на Timeout.
# Тут підставна функція не повертає відповідь,
# а одразу генерує помилку очікування.
def test_timeout(monkeypatch):
    fake_get = Mock(side_effect=requests.exceptions.Timeout("Timeout"))

    monkeypatch.setattr(api_client.requests, "get", fake_get)

    with pytest.raises(requests.exceptions.Timeout):
        api_client.fetch_response(CVE_ID)


# Перевіряю помилку з'єднання з сервером.
# Імітую ситуацію, коли з'єднання не вдалося встановити.
def test_connection_error(monkeypatch):
    fake_get = Mock(
        side_effect=requests.exceptions.ConnectionError("Connection failed")
    )

    monkeypatch.setattr(api_client.requests, "get", fake_get)

    with pytest.raises(requests.exceptions.ConnectionError):
        api_client.fetch_response(CVE_ID)


# Перевіряю, що програма приймає тільки статус 200.
# Наприклад, 202 не викликає помилки в raise_for_status(),
# але за методичкою нам потрібен саме 200.
def test_unexpected_status(monkeypatch):
    response = Mock(spec=requests.Response)
    response.status_code = 202

    fake_get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    with pytest.raises(ValueError):
        api_client.fetch_response(CVE_ID)


# Перевіряю ситуацію, коли сервер повернув неправильний JSON.
# response.json() у цьому випадку генерує JSONDecodeError.
def test_invalid_json(monkeypatch):
    response = Mock(spec=requests.Response)
    response.status_code = 200

    response.json.side_effect = requests.exceptions.JSONDecodeError(
        "Invalid JSON", "{}", 1
    )

    fake_get = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, "get", fake_get)

    with pytest.raises(requests.exceptions.JSONDecodeError):
        api_client.fetch_response(CVE_ID)
