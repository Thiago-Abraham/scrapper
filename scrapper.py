"""
Google Maps Scraper
Requiere:
  - SERPAPI_KEY en .env
  - SPREADSHEET_URL en .env
  - credentials.json de Google Service Account con acceso a la hoja
"""

import os
import re
import time
import requests
import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials

load_dotenv()

# ── Configuración ────────────────────────────────────────────────────────────

SERPAPI_KEY = os.environ["SERPAPI_KEY"]
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_FILE = os.path.join(SCRIPT_DIR, "credentials.json")
SPREADSHEET_URL = os.environ["SPREADSHEET_URL"]
SEARCH_SHEET_NAME = "Add your search url here"
RESULTS_SHEET_NAME = "Results"
DELAY_BETWEEN_REQUESTS = 2.5                   # segundos (igual que el Wait del flujo)

# ── Google Sheets ─────────────────────────────────────────────────────────────

def get_sheets_client():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    return gspread.authorize(creds)


def get_pending_searches(client):
    """Lee las filas donde Status está vacío."""
    sheet = client.open_by_url(SPREADSHEET_URL).worksheet(SEARCH_SHEET_NAME)
    rows = sheet.get_all_records()
    return [r for r in rows if not r.get("Status")]


def update_status(client, url: str, status: str):
    sheet = client.open_by_url(SPREADSHEET_URL).worksheet(SEARCH_SHEET_NAME)
    cell = sheet.find(url, in_column=1)
    if cell:
        status_col = sheet.row_values(1).index("Status") + 1
        sheet.update_cell(cell.row, status_col, status)


def append_results(client, results: list[dict], keyword: str):
    """Escribe/actualiza resultados en la hoja Results usando place_id como clave."""
    sheet = client.open_by_url(SPREADSHEET_URL).worksheet(RESULTS_SHEET_NAME)
    headers = sheet.row_values(1)
    if not headers:
        headers = list(results[0].keys()) if results else []
        sheet.append_row(headers)

    existing = sheet.get_all_records()
    existing_ids = {r.get("place_id") for r in existing if r.get("place_id")}

    new_rows = []
    for item in results:
        if item.get("place_id") not in existing_ids:
            row = [str(item.get(h, "")) for h in headers]
            new_rows.append(row)
            existing_ids.add(item.get("place_id"))

    if new_rows:
        keyword_row = [keyword if h == "title" else "" for h in headers]
        keyword_row_index = len(sheet.get_all_values()) + 1
        sheet.append_rows([keyword_row] + new_rows, value_input_option="RAW")
        sheet.format(f"{keyword_row_index}:{keyword_row_index}", {
            "backgroundColor": {"red": 0, "green": 1, "blue": 1}
        })
    print(f"  → {len(new_rows)} filas nuevas guardadas en Google Sheets")

# ── Parsing de URL ────────────────────────────────────────────────────────────

def extract_keyword_and_geo(url: str) -> tuple[str, str]:
    """
    Extrae keyword y coordenadas de una URL de Google Maps.
    Ej: https://www.google.com/maps/search/restaurants/@-34.6037,-58.3816,15z
    """
    keyword_match = re.search(r"/search/([^/@]+)", url)
    geo_match = re.search(r"(@[^/?]+)", url)

    if not keyword_match or not geo_match:
        raise ValueError(f"No se pudo parsear la URL: {url}")

    keyword = requests.utils.unquote(keyword_match.group(1).replace("+", " "))
    geo = geo_match.group(1)
    return keyword, geo

# ── SerpAPI ───────────────────────────────────────────────────────────────────

def scrape_google_maps(keyword: str, geo: str) -> list[dict]:
    """Pagina por todos los resultados de Google Maps y devuelve la lista completa."""
    all_results = []
    start = 0

    while True:
        params = {
            "engine": "google_maps",
            "q": keyword,
            "ll": geo,
            "type": "search",
            "start": start,
            "api_key": SERPAPI_KEY,
        }

        print(f"  Consultando SerpAPI: q={keyword!r}, start={start}")
        response = requests.get("https://serpapi.com/search.json", params=params)
        response.raise_for_status()
        data = response.json()

        local_results = data.get("local_results", [])
        for r in local_results:
            pid = r.get("place_id", "")
            r["google_maps_url"] = f"https://www.google.com/maps/place/?q=place_id:{pid}" if pid else ""
        all_results.extend(local_results)
        print(f"  → {len(local_results)} resultados en esta página")

        pagination = data.get("serpapi_pagination", {})
        next_url = pagination.get("next")

        if not next_url:
            break

        next_start_match = re.search(r"start=(\d+)", next_url)
        if not next_start_match:
            break

        start = int(next_start_match.group(1))
        time.sleep(DELAY_BETWEEN_REQUESTS)

    return all_results


def deduplicate(results: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for item in results:
        pid = item.get("place_id")
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(item)
    return unique

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    client = get_sheets_client()

    pending = get_pending_searches(client)
    if not pending:
        print("No hay búsquedas pendientes.")
        return

    print(f"{len(pending)} búsqueda(s) pendiente(s).\n")

    for row in pending:
        url = row.get("URL", "").strip()
        if not url:
            continue

        print(f"Procesando: {url}")
        try:
            keyword, geo = extract_keyword_and_geo(url)
            print(f"  keyword={keyword!r}, geo={geo!r}")

            results = scrape_google_maps(keyword, geo)
            results = deduplicate(results)
            results = [r for r in results if r]  # filtra nulos

            print(f"  Total resultados únicos: {len(results)}")

            if results:
                append_results(client, results, keyword)

            update_status(client, url, "✅")
            print(f"  Estado actualizado a ✅\n")

        except Exception as e:
            print(f"  ERROR: {e}")
            update_status(client, url, "❌")

        time.sleep(DELAY_BETWEEN_REQUESTS)


if __name__ == "__main__":
    main()
