from typing import Any

import requests

from app.services.geo import haversine_distance_km


TOWNSHIP_NAME_ALIASES = {
    "mingaladon": "Mingaladon Township",
    "mingaladon township": "Mingaladon Township",
    "mingalardon": "Mingaladon Township",
    "mingalardon township": "Mingaladon Township",
    "mingalar don": "Mingaladon Township",
    "mingalar don township": "Mingaladon Township",
    "မင်္ဂလာဒုံ": "Mingaladon Township",
    "မင်္ဂလာဒုံ township": "Mingaladon Township",
    "north okkalapa": "North Okkalapa Township",
    "north okkalapa township": "North Okkalapa Township",
    "north okalapa": "North Okkalapa Township",
    "north okalapa township": "North Okkalapa Township",
    "မြောက်ဥက္ကလာပ": "North Okkalapa Township",
    "မြောက်ဥက္ကလာပ township": "North Okkalapa Township",
    "south okkalapa": "South Okkalapa Township",
    "south okkalapa township": "South Okkalapa Township",
    "south okalapa": "South Okkalapa Township",
    "south okalapa township": "South Okkalapa Township",
    "တောင်ဥက္ကလာပ": "South Okkalapa Township",
    "တောင်ဥက္ကလာပ township": "South Okkalapa Township",
}

YANGON_TOWNSHIP_REFERENCES: list[tuple[str, float, float]] = [
    ("Ahlone Township", 16.7880, 96.1320),
    ("Bahan Township", 16.8152, 96.1738),
    ("Botahtaung Township", 16.7710, 96.1780),
    ("Dagon Township", 16.7869, 96.1430),
    ("Dawbon Township", 16.7820, 96.2050),
    ("Hlaing Township", 16.8406, 96.1158),
    ("Insein Township", 16.9070, 96.1030),
    ("Kamayut Township", 16.8241, 96.1492),
    ("Kyimyindaing Township", 16.7930, 96.1230),
    ("Lanmadaw Township", 16.7799, 96.1265),
    ("Latha Township", 16.7750, 96.1530),
    ("Mayangone Township", 16.8688, 96.1506),
    ("Mingaladon Township", 17.0018, 96.1466),
    ("Mingalartaungnyunt Township", 16.7940, 96.1690),
    ("North Okkalapa Township", 16.8921, 96.1539),
    ("South Okkalapa Township", 16.8460, 96.1900),
    ("Pabedan Township", 16.7780, 96.1570),
    ("Pazundaung Township", 16.7830, 96.1850),
    ("Sanchaung Township", 16.8060, 96.1300),
    ("Tamwe Township", 16.8140, 96.1660),
    ("Thaketa Township", 16.7900, 96.2160),
    ("Thingangyun Township", 16.8270, 96.1990),
    ("Yankin Township", 16.8400, 96.1690),
    ("Hlaing Tharyar Township", 16.8600, 96.0500),
    ("Shwepyithar Township", 16.9610, 96.0900),
    ("North Dagon Township", 16.9230, 96.2200),
    ("East Dagon Township", 16.8720, 96.2350),
    ("South Dagon Township", 16.8150, 96.2350),
    ("Dagon Seikkan Township", 16.7820, 96.2450),
    ("Thanlyin Township", 16.7600, 96.2600),
]


def _normalize_township_name(value: str | None) -> str | None:
    if not value:
        return None
    normalized = " ".join(value.replace("မြို့နယ်", " Township").split())
    return TOWNSHIP_NAME_ALIASES.get(normalized.lower(), normalized)


def _township_candidate(value: str | None) -> str | None:
    if not value:
        return None

    normalized = _normalize_township_name(value)
    if not normalized:
        return None
    if normalized.lower() in TOWNSHIP_NAME_ALIASES:
        return TOWNSHIP_NAME_ALIASES[normalized.lower()]
    if "township" in value.lower() or "မြို့နယ်" in value:
        return normalized
    return None


def _nearest_township_center(latitude: float, longitude: float, candidates: list[tuple[str, float, float]]) -> str:
    township, _, _ = min(
        candidates,
        key=lambda item: haversine_distance_km(latitude, longitude, item[1], item[2]),
    )
    return township


def _fallback_yangon_township(latitude: float, longitude: float) -> str | None:
    # Trusted VMS reference for major Yangon townships. These are center points,
    # so this is still an approximation; official township polygons should
    # replace this for boundary-grade production accuracy.
    if 16.70 <= latitude <= 17.05 and 96.03 <= longitude <= 96.28:
        return _nearest_township_center(latitude, longitude, YANGON_TOWNSHIP_REFERENCES)
    return None


def resolve_township(latitude: float, longitude: float) -> str | None:
    local_township = _fallback_yangon_township(latitude, longitude)
    if local_township:
        return local_township

    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={
                "format": "jsonv2",
                "lat": latitude,
                "lon": longitude,
                "zoom": 14,
                "addressdetails": 1,
            },
            headers={"User-Agent": "vehicle-management-system/1.0"},
            timeout=8,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
    except requests.RequestException:
        return None

    address = payload.get("address") or {}
    candidates = [
        address.get("city_district"),
        address.get("municipality"),
        address.get("town"),
        address.get("suburb"),
        address.get("borough"),
        address.get("district"),
        address.get("city"),
        address.get("county"),
        address.get("state_district"),
    ]
    for candidate in candidates:
        township = _township_candidate(candidate)
        if township:
            return township

    display_name = payload.get("display_name") or ""
    for part in [item.strip() for item in display_name.split(",")]:
        township = _township_candidate(part)
        if township:
            return township

    return None
