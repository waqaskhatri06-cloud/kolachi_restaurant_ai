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
    """Search menu by exact item, code, category, or meaningful item words."""
    import re
    query = query.strip().lower()
    if not query:
        return []

    def normalize(value: str) -> str:
        return " ".join(re.findall(r"[a-z0-9]+", value.lower()))

    normalized_query = normalize(query)
    menu = load_menu()

    # Prefer exact item/code/category matches so unrelated dishes never appear.
    exact = [
        item for item in menu
        if normalized_query == normalize(item["item"])
        or normalized_query == normalize(item["code"])
        or normalized_query == normalize(item["category"])
    ]
    if exact:
        return exact

    # Then look for the complete phrase inside item/category names.
    phrase_matches = [
        item for item in menu
        if normalized_query in normalize(item["item"])
        or normalized_query in normalize(item["category"])
    ]
    if phrase_matches:
        return phrase_matches

    # Finally, match all meaningful words in an item's name.
    words = set(normalized_query.split())
    if not words:
        return []
    return [
        item for item in menu
        if words.issubset(set(normalize(item["item"]).split()))
    ]


if __name__ == "__main__":
    menu = load_menu()
    policies = load_policies()

    print("Total menu items:", len(menu))
    print("Restaurant:", policies["project"])
    print("\nSoup results:")

    for item in search_menu("soup"):
        print(item["item"], "- Rs", item["price_pkr"])