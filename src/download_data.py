import requests
from pathlib import Path

ARTICLES = [
    "Albert Einstein",
    "Theory of relativity",
    "Max Planck",
    "Niels Bohr",
    "Quantum mechanics",
]

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def download_article(title):
    url = "https://en.wikipedia.org/w/api.php"

    params = {
        "action": "query",
        "prop": "extracts",
        "explaintext": True,
        "titles": title,
        "format": "json",
        "redirects": 1,
    }

    response = requests.get(
        url,
        params=params,
        timeout=30,
        headers={
            "User-Agent": "KnowledgeGraphTutorial/1.0"
        },
    )

    response.raise_for_status()

    data = response.json()

    pages = data["query"]["pages"]

    page = next(iter(pages.values()))

    text = page.get("extract", "")

    if not text:
        raise RuntimeError(f"No text found for {title}")

    filename = title.lower().replace(" ", "_") + ".txt"

    output_path = DATA_DIR / filename

    output_path.write_text(
        text,
        encoding="utf-8"
    )

    print(f"Downloaded: {title}")
    print(f"Saved to: {output_path}")
    print(f"Characters: {len(text):,}")
    print()


for article in ARTICLES:
    download_article(article)