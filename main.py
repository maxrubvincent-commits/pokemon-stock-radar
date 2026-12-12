import os, json, re, hashlib, time
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
import requests
from bs4 import BeautifulSoup

CONFIG = json.loads(Path("config.json").read_text(encoding="utf-8"))
WEBHOOK = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
STATE_PATH = Path("state.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PokemonStockRadar/1.0; +https://github.com/)",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"
}

def load_state():
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_state(state):
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

def discover_search_urls():
    # Search URLs are public Fnac search pages; discovery is best-effort.
    terms = CONFIG.get("search_terms", [])
    return [(term, f"https://www.fnac.com/SearchResult/ResultList.aspx?Search={quote(term)}")
            for term in terms]

def get_page(url):
    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()
    return response.text

def parse_search_results(html):
    soup = BeautifulSoup(html, "html.parser")
    found = {}
    # Fnac markup can change. Only extract product cards with a real product URL.
    selectors = [
        "article.Article-item",
        "div.Article-item",
        "[data-testid='product-card']",
        "div[class*='Article-item']"
    ]
    cards = []
    for selector in selectors:
        cards = soup.select(selector)
        if cards:
            break
    for card in cards:
        link = card.select_one("a[href*='/a']") or card.select_one("a[href]")
        if not link:
            continue
        href = link.get("href", "")
        if href.startswith("/"):
            href = "https://www.fnac.com" + href
        if not href.startswith("https://www.fnac.com/"):
            continue
        title = " ".join(card.get_text(" ", strip=True).split())
        if not title or len(title) < 5:
            continue
        price_el = card.select_one("[class*='price'], [data-testid*='price']")
        price = price_el.get_text(" ", strip=True) if price_el else "Prix à vérifier"
        key = hashlib.sha256(href.split("?")[0].encode()).hexdigest()
        found[key] = {"title": title[:180], "url": href, "price": price[:80]}
    return list(found.values())

def classify(title):
    t = title.lower()
    if any(x in t for x in ["ultra premium", "ultra-premium", "upc"]):
        return "UPC", 0
    if "elite trainer" in t or " etb" in f" {t} ":
        return "ETB", 1
    if "display" in t or "booster box" in t:
        return "Display", 2
    if "coffret" in t or "collection" in t:
        return "Coffret", 3
    if "booster" in t or "pack" in t:
        return "Booster", 4
    return "Pokémon", 5

def send_alert(item, category):
    if not WEBHOOK:
        print("DISCORD_WEBHOOK_URL absent : alerte non envoyée.")
        return
    embed = {
        "title": f"🔎 Produit Pokémon repéré — {category}",
        "url": item["url"],
        "description": (
            f"**Produit :** {item['title']}\n"
            f"**Prix affiché :** {item['price']}\n"
            "**Magasins :** disponibilité magasin non confirmée automatiquement.\n"
            "Ouvre la fiche Fnac et sélectionne chaque magasin pour vérifier le stock."
        ),
        "footer": {"text": "Pokémon Stock Radar • Détection produit, pas confirmation de stock"},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    r = requests.post(WEBHOOK, json={"embeds": [embed]}, timeout=20)
    r.raise_for_status()

def main():
    if not WEBHOOK:
        print("Configuration manquante : ajouter le secret DISCORD_WEBHOOK_URL.")
    state = load_state()
    candidates = []
    for term, url in discover_search_urls():
        print(f"Recherche : {term}")
        try:
            html = get_page(url)
            for item in parse_search_results(html):
                category, priority = classify(item["title"])
                item.update({"category": category, "priority": priority, "search_term": term})
                candidates.append(item)
        except requests.RequestException as exc:
            print(f"Page inaccessible ({term}) : {exc}")
        time.sleep(3)

    # Deduplicate across search terms and sort UPC first.
    unique = {}
    for item in candidates:
        unique[item["url"].split("?")[0]] = item
    items = sorted(unique.values(), key=lambda x: (x["priority"], x["title"].lower()))

    print(f"{len(items)} produits détectés (si la page Fnac expose les cartes attendues).")
    for item in items:
        key = hashlib.sha256(item["url"].split("?")[0].encode()).hexdigest()
        if key not in state:
            print(f"Nouveau produit : [{item['category']}] {item['title']}")
            send_alert(item, item["category"])
            state[key] = {
                "title": item["title"],
                "url": item["url"],
                "first_seen": datetime.now(timezone.utc).isoformat()
            }
    save_state(state)
    print("Terminé. Les stocks magasin doivent être vérifiés sur la fiche Fnac.")

if __name__ == "__main__":
    main()
