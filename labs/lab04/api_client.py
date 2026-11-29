import os

import requests

NVD_API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"


def build_headers():
    """headers створює словник із заголовками, api_key записує API-ключ(чкщо його немає то буде None)
    потім перевірка значення, i якщо ключ непорожній то додаємо його в словник заголовків.
    """
    headers = {"Accept": "application/json"}

    api_key = os.getenv("NVD_API_KEY")

    if api_key is not None:
        api_key = api_key.strip()

        if api_key:
            headers["apiKey"] = api_key

    return headers


def fetch_response(cve_id):
    """приймає cve id, тоді requests.get() звертається до сервера NVD(National Vulnerability Database -
    це безкоштовний державний «каталог дірок» у програмах та пристроях)
    response.raise_for_status() - перевіряє HTTP-помилки, якщо сервер поверне, наприклад, 404 або 500,
    бібліотека згенерує виняток
    i потім ретурном отримую джсон
    """
    response = requests.get(
        NVD_API_URL,
        params={"cveId": cve_id},
        headers=build_headers(),
        timeout=(3.05, 10),
        allow_redirects=False,
    )

    response.raise_for_status()

    if response.status_code != 200:
        raise ValueError("Unexpected HTTP status")

    return response.json()
