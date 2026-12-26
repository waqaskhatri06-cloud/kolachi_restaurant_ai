import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_menu():
    with (BASE_DIR / "menu.csv").open(
        encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def load_policies():
    with (BASE_DIR / "policies.json").open(
        encoding="utf-8-sig"
    ) as file:
        return json.load(file)


def search_menu(query: str):
    query = query.strip().lower()
    if not query:
        return []

    return [
        item for item in load_menu()
        if query in item["item"].lower()
        or query == item["code"].lower()
        or query == item["category"].lower()
    ]

if __name__ == "__main__":
    menu = load_menu()
    policies = load_policies()

    print("Total menu items:", len(menu))
    print("Restaurant:", policies["project"])
    print("\nSoup results:")

    for item in search_menu("soup"):
        print(item["item"], "- Rs", item["price_pkr"])