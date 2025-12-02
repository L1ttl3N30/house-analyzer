import re
from typing import Dict, Any, Optional


PRICE_PATTERN = re.compile(
    r"(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(triệu|tr|tỷ|ty|usd|\$|vnd)?",
    re.IGNORECASE,
)

AREA_PATTERN = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(m2|m²|m vuông|sqm|m\s*2)",
    re.IGNORECASE,
)

BEDROOM_PATTERN = re.compile(
    r"(\d+)\s*(pn|phòng ngủ|phong ngu|br|bed|bedroom)",
    re.IGNORECASE,
)

BATHROOM_PATTERN = re.compile(
    r"(\d+)\s*(wc|toilet|bath|bathroom)",
    re.IGNORECASE,
)


def _clean_number(num_str: str) -> Optional[float]:
    """
    Heuristic cleaner for numbers appearing in property ads.
    - Handles "12.5", "12,5", "12.500.000", "12,500,000".
    """
    if not num_str:
        return None

    # Replace commas with dots if there is only one comma and no dot
    if "," in num_str and "." not in num_str:
        num_str = num_str.replace(",", ".")

    # If there are multiple separators, assume it's a thousands grouping and strip all non-digits
    if num_str.count(".") > 1 or num_str.count(",") > 1:
        digits_only = re.sub(r"[^\d]", "", num_str)
        if digits_only:
            return float(digits_only)

    # Otherwise, keep a single decimal separator
    cleaned = re.sub(r"[^\d.]", "", num_str)
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_price(text: str) -> Dict[str, Any]:
    """
    Try to extract a price and currency from the text.
    Assumes VND by default. Handles Vietnamese-style "triệu", "tỷ".
    """
    match = PRICE_PATTERN.search(text)
    if not match:
        return {"price": None, "price_raw": None, "currency": None}

    number_str, unit = match.groups()
    unit = (unit or "").lower()
    base_value = _clean_number(number_str)
    if base_value is None:
        return {"price": None, "price_raw": match.group(0), "currency": None}

    currency = "VND"
    price_value = base_value

    if unit in ("triệu", "tr"):
        price_value = base_value * 1_000_000
    elif unit in ("tỷ", "ty"):
        price_value = base_value * 1_000_000_000
    elif unit in ("usd", "$"):
        currency = "USD"
        price_value = base_value
    elif unit == "vnd" or unit == "":
        currency = "VND"
        price_value = base_value

    return {
        "price": price_value,
        "price_raw": match.group(0).strip(),
        "currency": currency,
    }


def _parse_area(text: str) -> Dict[str, Any]:
    match = AREA_PATTERN.search(text)
    if not match:
        return {"area_m2": None, "area_raw": None}
    number_str, _ = match.groups()
    value = _clean_number(number_str)
    return {"area_m2": value, "area_raw": match.group(0).strip()}


def _parse_bedrooms(text: str) -> Optional[int]:
    match = BEDROOM_PATTERN.search(text)
    if not match:
        return None
    num_str, _ = match.groups()
    try:
        return int(num_str)
    except ValueError:
        return None


def _parse_bathrooms(text: str) -> Optional[int]:
    match = BATHROOM_PATTERN.search(text)
    if not match:
        return None
    num_str, _ = match.groups()
    try:
        return int(num_str)
    except ValueError:
        return None


def _parse_property_type(text: str) -> Optional[str]:
    lower = text.lower()
    if "chung cư" in lower or "căn hộ" in lower or "can ho" in lower or "apartment" in lower:
        return "apartment"
    if "nhà nguyên căn" in lower or "nha nguyen can" in lower or "house" in lower:
        return "house"
    if "phòng trọ" in lower or "phong tro" in lower or "room" in lower:
        return "room"
    if "studio" in lower:
        return "studio"
    return None


def _parse_location(text: str) -> Optional[str]:
    """
    Very simple heuristic for location:
    - finds first occurrence of 'quận', 'q.', 'district', 'phường', 'p.' and returns
      that word plus some trailing text.
    """
    lower = text.lower()
    markers = ["quận", "q.", "district", "phường", "p."]
    idx = -1
    marker_used = None
    for m in markers:
        pos = lower.find(m)
        if pos != -1 and (idx == -1 or pos < idx):
            idx = pos
            marker_used = m
    if idx == -1:
        return None

    snippet = text[idx:]
    # Trim at newline or after some reasonable length
    snippet = snippet.split("\n", 1)[0]
    if len(snippet) > 120:
        snippet = snippet[:120] + "..."
    return snippet.strip()


def parse_property_text(text: str) -> Dict[str, Any]:
    """
    Parse raw text into structured fields.
    This function is intentionally simple and easy to extend for different markets.
    """
    lower = text.lower()

    price_info = _parse_price(text)
    area_info = _parse_area(text)
    bedrooms = _parse_bedrooms(text)
    bathrooms = _parse_bathrooms(text)
    property_type = _parse_property_type(text)
    location_text = _parse_location(text)

    # Parking & furnished: basic keyword checks
    parking = None
    if "gara" in lower or "garage" in lower:
        parking = "garage"
    elif "đậu xe" in lower or "dau xe" in lower or "parking" in lower:
        parking = "street"

    furnished = None
    if "full nội thất" in lower or "đầy đủ nội thất" in lower or "full furniture" in lower:
        furnished = "yes"
    elif "không nội thất" in lower or "no furniture" in lower:
        furnished = "no"

    return {
        "price": price_info.get("price"),
        "price_raw": price_info.get("price_raw"),
        "currency": price_info.get("currency"),
        "area_m2": area_info.get("area_m2"),
        "area_raw": area_info.get("area_raw"),
        "bedrooms": bedrooms,
        "bathrooms": bathrooms,
        "parking": parking,
        "furnished": furnished,
        "location_text": location_text,
        "floor": None,  # can be extended with more regexes
        "property_type": property_type,
    }
