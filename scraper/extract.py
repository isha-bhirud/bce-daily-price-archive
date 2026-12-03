"""Extract the three commodity sections from a BCE homepage response."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from bs4 import BeautifulSoup, Tag

SOURCE_URL = "https://www.bce.net.in/"
CATEGORIES = {
    "Oilseeds": [
        "Gr. Kernel", "Gr. Bolds 60/70", "Gr. Javas 60/70", "Gr Javas 70/80",
        "Gr.Javas 80/90", "Kardiseed 2pct Crug/Expor Qly",
        "Seasameseed Whitish 98/2/FFA/1FM", "Whitish 95/5/FFA/1FM",
        "Brown 48/2 FFA/4 FM", "Brown 48/3 FFA/4 FM",
        "Brown 48/4 FM/* No FFA Guarantee", "Sunflower Seed", "Nigerseed 4 Pct FM",
        "Castorseed Bombay", "Castorseed Disa", "Castorseed Hyderabad",
    ],
    "Oils": [
        "G.Nut Raw", "Kardi Expeller", "Sesame Expeller", "Sunflower Exp.",
        "Sunflower Exp.Ref.", "Cottonseed(Refined)", "Refined Palm Oil",
        "Soyabean Ref.", "Imp.Soyabean Crude", "Rapeseed Ref.", "Rapeseed Exp.",
        "Copra white", "Rice Bran 4-7% FFA", "Rice Bran", "Linseed",
        "Castor Comm.", "F.S.G.", "F.S.G.Kandla", "Mowra", "Neem", "Karanji",
    ],
    "Deoiled Cakes": [
        "G.N.Extr.45%", "Kardi Extr", "Sesame Extr", "Cottonseed Extr",
        "Undec Cottonseed", "Rice Bran Extr.", "Sunflower Extr.",
        "Rapeseed Extr.", "Soyameal 48%", "Castor Extr.",
    ],
}
_HEADING = {
    "Oilseeds": re.compile(r"^\s*oil\s*seeds?\s*(?:\(|$)", re.I),
    "Oils": re.compile(r"^\s*oils?\s*(?:\(|$)", re.I),
    "Deoiled Cakes": re.compile(r"^\s*deoiled\s+(?:cakes?|oilcakes?)\s*(?:\(|$)", re.I),
}
_DATE = re.compile(r"(?:rates?\s+in\s+rupees\s+as\s+on|as\s+on)\s*[:\-]?\s*(\d{1,2}[-/.]\d{1,2}[-/.]\d{4})", re.I)


def _text(el: Tag) -> str:
    return " ".join(el.stripped_strings).replace("\xa0", " ").strip()


def _category_heading(soup: BeautifulSoup, category: str) -> Tag:
    for el in soup.find_all(re.compile(r"^(h[1-6]|b|strong|caption|td|p|div)$", re.I)):
        if _HEADING[category].search(_text(el)):
            return el
    raise ValueError(f"Could not find BCE section heading: {category}")


def _section_rows(heading: Tag) -> list[Tag]:
    # BCE has published the rates as either an HTML table or adjacent textual rows.
    # Locate the next table after this structural heading, without assuming table indexes.
    parent = heading.find_parent("table")
    if parent:
        return parent.find_all("tr")
    table = heading.find_next("table")
    return table.find_all("tr") if table else []


def _row_parts(row: Tag) -> tuple[str, str] | None:
    cells = row.find_all(["td", "th"], recursive=False)
    if len(cells) >= 2:
        return _text(cells[0]), _text(cells[-1])
    value = _text(row)
    match = re.match(r"^(.+?)\s+(-|\d[\d,]*(?:\.\d+)?)$", value)
    return (match.group(1).strip(), match.group(2)) if match else None


def extract_snapshot(html: str) -> tuple[date, list[dict]]:
    soup = BeautifulSoup(html, "html.parser")
    page_text = " ".join(soup.stripped_strings).replace("\xa0", " ")
    date_match = _DATE.search(page_text)
    if not date_match:
        raise ValueError("Source rate date was not found in the BCE page")
    source_date = date_match.group(1).replace("/", "-").replace(".", "-")
    # BCE date is displayed day-month-year.
    parsed_date = date.fromisoformat("-".join([source_date.split("-")[2], *reversed(source_date.split("-")[:2])]))

    records: list[dict] = []
    for category, expected_names in CATEGORIES.items():
        heading = _category_heading(soup, category)
        candidates = []
        for row in _section_rows(heading):
            parts = _row_parts(row)
            if parts:
                name, price_text = parts
                if name.strip() in expected_names:
                    candidates.append((name.strip(), price_text.strip()))
        found = {name: value for name, value in candidates}
        missing = [name for name in expected_names if name not in found]
        if missing:
            raise ValueError(f"{category}: missing {len(missing)} expected commodity row(s): {', '.join(missing)}")
        unit_match = re.search(r"\(([^()]*(?:kgs?|M\.T\.)[^()]*)\)", _text(heading), re.I)
        unit = unit_match.group(1).strip() if unit_match else {
            "Oilseeds": "per 100 Kgs", "Oils": "per 10 Kgs", "Deoiled Cakes": "per M.T."
        }[category]
        for name in expected_names:
            raw_price = found[name]
            if raw_price == "-":
                price = None
            else:
                try:
                    price = float(Decimal(raw_price.replace(",", "")))
                except InvalidOperation as exc:
                    raise ValueError(f"Invalid price for {name}: {raw_price!r}") from exc
            records.append({"commodity": name, "category": category, "unit": unit, "price": price})
    if len(records) != 47:
        raise ValueError(f"Expected 47 commodity records, extracted {len(records)}")
    return parsed_date, records
