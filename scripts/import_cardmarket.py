import json
import requests
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://downloads.s3.cardmarket.com/productCatalog"
HEAD = {"User-Agent": "PokeMarketTracker/1.0 (daily public price feed importer)"}
HISTORY_LIMIT = 7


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
            "expansion": (product.get("expansionName") or "").strip() or None,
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
    out = ROOT / "public" / "data"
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
