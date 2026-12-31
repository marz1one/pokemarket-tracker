import json
import requests
from datetime import datetime, timezone
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://downloads.s3.cardmarket.com/productCatalog"
HEAD = {"User-Agent": "PokeMarketTracker/1.0 (daily public price feed importer)"}
HISTORY_LIMIT = 7

EXPANSIONS_URL = "https://www.cardmarket.com/fr/Pokemon/Products/Singles?searchMode=v2&idCategory=51"

class ExpansionParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_expansions = False
        self.in_option = False
        self.option_id = None
        self.option_text = []
        self.expansions = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "select" and attrs.get("name") == "idExpansion":
            self.in_expansions = True
        elif tag == "option" and self.in_expansions:
            self.in_option = True
            self.option_id = attrs.get("value")
            self.option_text = []

    def handle_data(self, data):
        if self.in_option:
            self.option_text.append(data)

    def handle_endtag(self, tag):
        if tag == "option" and self.in_option:
            name = " ".join("".join(self.option_text).split())
            try:
                expansion_id = int(self.option_id)
            except (TypeError, ValueError):
                expansion_id = 0
            if expansion_id > 0 and name:
                self.expansions[str(expansion_id)] = name
            self.in_option = False
        elif tag == "select" and self.in_expansions:
            self.in_expansions = False


def load_expansions(out):
    cache = out / "expansions.json"
    expansions = {}
    try:
        response = requests.get(EXPANSIONS_URL, headers=HEAD, timeout=60)
        response.raise_for_status()
        parser = ExpansionParser()
        parser.feed(response.text)
        expansions = parser.expansions
        if expansions:
            cache.write_text(json.dumps(expansions, ensure_ascii=False) + "\\n", encoding="utf-8")
    except requests.RequestException as exc:
        print(f"Expansion names could not be refreshed: {exc}")
    if not expansions and cache.exists():
        try:
            expansions = json.loads(cache.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            expansions = {}
    print(f"{len(expansions)} French expansion names loaded")
    return expansions



def get(url):
    response = requests.get(url, headers=HEAD, timeout=240)
    response.raise_for_status()
    return response.json()


def as_number(value):
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def main():
    products_doc = get(f"{BASE}/productList/products_singles_6.json")
    prices_doc = get(f"{BASE}/priceGuide/price_guide_6.json")
    products = products_doc.get("products", [])
    prices = prices_doc.get("priceGuides", [])
    out = ROOT / "public" / "data"
    out.mkdir(parents=True, exist_ok=True)
    expansions = load_expansions(out)
    by_id = {
        int(item["idProduct"]): item
        for item in prices
        if item.get("idProduct") is not None
    }

    cards = []
    for product in products:
        product_id = int(product["idProduct"])
        guide = by_id.get(product_id, {})
        cards.append({
            "id": product_id,
            "name": product.get("name") or "Produit sans nom",
            "expansionId": product.get("idExpansion"),
            "expansion": expansions.get(str(product.get("idExpansion"))),
            "number": str(product.get("number") or ""),
            "rarity": product.get("rarity"),
            "low": as_number(guide.get("low")),
            "trend": as_number(guide.get("trend")),
            "avg": as_number(guide.get("avg")),
            "avg1": as_number(guide.get("avg1")),
            "avg7": as_number(guide.get("avg7")),
            "avg30": as_number(guide.get("avg30")),
            "imageUrl": None,
        })

    date = datetime.now(timezone.utc).date().isoformat()
    payload = {
        "date": date,
        "source": "Cardmarket public price guide",
        "cards": cards,
    }
    history_dir = out / "history"
    history_dir.mkdir(parents=True, exist_ok=True)

    latest_path = out / "latest.json"
    # Preserve the last successful daily price observations in a compact file.
    trend_path = history_dir / "trends.json"
    observations = []
    if trend_path.exists():
        try:
            old = json.loads(trend_path.read_text(encoding="utf-8"))
            observations = old.get("observations", [])
        except (json.JSONDecodeError, OSError):
            observations = []
    elif latest_path.exists():
        # Seed the new history with the previous latest file when upgrading.
        try:
            previous = json.loads(latest_path.read_text(encoding="utf-8"))
            if previous.get("date") and previous.get("date") != date:
                observations.append({
                    "date": previous["date"],
                    "prices": {
                        str(card["id"]): card.get("avg")
                        for card in previous.get("cards", [])
                        if card.get("id") is not None and card.get("avg") is not None
                    },
                })
        except (json.JSONDecodeError, OSError):
            pass

    observations = [item for item in observations if item.get("date") != date]
    observations.append({
        "date": date,
        "prices": {
            str(card["id"]): card["avg"]
            for card in cards
            if card.get("id") is not None and card.get("avg") is not None
        },
    })
    observations.sort(key=lambda item: item.get("date", ""))
    observations = observations[-HISTORY_LIMIT:]

    latest_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    (history_dir / f"{date}.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    trend_path.write_text(
        json.dumps({"observations": observations}, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"{len(cards)} products exported for {date}; {len(observations)} daily observations retained")


if __name__ == "__main__":
    main()
