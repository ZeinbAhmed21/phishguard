"""Lexical URL risk signals (FR-F7).

No network calls: every signal is computed from the URL string itself, so the
feature set is reproducible and works offline.
"""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse

BRANDS = [
    "paypal", "microsoft", "apple", "google", "amazon", "bankofamerica", "chase",
    "wellsfargo", "hsbc", "dhl", "fedex", "ups", "netflix", "facebook",
    "instagram", "linkedin", "github", "dropbox", "adobe", "outlook", "icloud",
    "spotify", "whatsapp", "steam", "binance", "coinbase", "vodafone",
]

SUSPICIOUS_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "ru", "cn",
                   "click", "link", "work", "zip", "rest", "buzz", "icu"}

LOGIN_WORDS = ("login", "log-in", "signin", "sign-in", "verify", "verification",
               "secure", "account", "auth", "recover", "password", "update")
URGENCY_WORDS = ("urgent", "verification", "required", "now", "alert", "confirm",
                 "suspended", "secure", "immediate", "action")

MULTI_PART_SUFFIXES = {"co.uk", "com.br", "com.au", "co.in", "com.eg", "co.za"}


def _edit_distance_one(a: str, b: str) -> bool:
    """True when a and b differ by exactly one insert / delete / substitute."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    short, long = (a, b) if len(a) < len(b) else (b, a)
    i = j = 0
    skipped = False
    while i < len(short) and j < len(long):
        if short[i] != long[j]:
            if skipped:
                return False
            skipped = True
            j += 1
            continue
        i += 1
        j += 1
    return True


def _registrable_domain(labels: list[str]) -> str:
    if len(labels) < 2:
        return ".".join(labels)
    last_two = ".".join(labels[-2:])
    if last_two in MULTI_PART_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return last_two


def analyse_url(raw_url: str) -> dict:
    """Return {'signals': [...], 'details': {...}, 'host': str, 'score': int}."""
    raw_url = (raw_url or "").strip()
    candidate = raw_url if re.match(r"^[a-z][a-z0-9+.-]*://", raw_url, re.I) else "http://" + raw_url
    parsed = urlparse(candidate)
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    query = (parsed.query or "").lower()
    labels = [lbl for lbl in host.split(".") if lbl]
    signals: list[dict] = []

    def add(name: str, detail: str) -> None:
        signals.append({"name": name, "detail": detail})

    # 1. IP address used as the host
    try:
        ipaddress.ip_address(host)
        add("ip-host", f"host is a raw IP address ({host})")
    except ValueError:
        pass

    # 2. No HTTPS
    if parsed.scheme.lower() == "http":
        add("no-https", "link uses plain HTTP")

    # 3. Login / credential path
    if any(word in path for word in LOGIN_WORDS) or any(word in query for word in LOGIN_WORDS):
        add("login-path", f"path asks for credentials ({path or '/'})")

    # 4. Hyphen-heavy host
    if host.count("-") >= 2:
        add("hyphen-heavy", f"host contains {host.count('-')} hyphens")

    # 5. Suspicious TLD
    tld = labels[-1] if labels else ""
    if tld in SUSPICIOUS_TLDS:
        add("suspicious-tld", f"top-level domain .{tld} is heavily abused")

    # 6. Brand handling
    registrable = _registrable_domain(labels)
    reg_label = registrable.split(".")[0] if registrable else ""
    sub_labels = labels[:-2] if len(labels) > 2 else []

    typosquat_found = None
    for label in labels[:-1]:
        base = label.split("-")[0]
        for brand in BRANDS:
            if base == brand:
                continue
            if len(base) >= 4 and _edit_distance_one(base, brand):
                typosquat_found = (base, brand)
                break
        if typosquat_found:
            break
    if typosquat_found:
        add("typosquat", f"'{typosquat_found[0]}' is one character away from '{typosquat_found[1]}'")

    brand_in_sub = None
    for label in sub_labels:
        for brand in BRANDS:
            if brand in label.replace("-", ""):
                brand_in_sub = brand
                break
        if brand_in_sub:
            break

    if brand_in_sub:
        add("brand-in-subdomain", f"brand '{brand_in_sub}' appears in a subdomain")
        sub_joined = ".".join(sub_labels)
        if any(f"{brand_in_sub}.{t}" in sub_joined for t in ("com", "net", "org", "co")):
            add("subdomain-spoof", f"'{brand_in_sub}' is used as a fake domain prefix")

    if typosquat_found or brand_in_sub:
        add("brand-lookalike", "host imitates a well-known brand")
    else:
        for brand in BRANDS:
            if brand in host.replace("-", "") and reg_label != brand:
                add("brand-lookalike", f"brand '{brand}' in a host it does not own")
                break

    # 7. Urgency words inside the hostname
    host_words = host.replace("-", " ")
    for word in URGENCY_WORDS:
        if re.search(rf"\b{word}\b", host_words):
            add("urgency-in-host", f"hostname uses pressure word '{word}'")
            break

    names = [s["name"] for s in signals]
    score = sum(2 if n in ("typosquat", "subdomain-spoof", "ip-host", "brand-lookalike") else 1
                for n in names)
    return {"signals": names, "details": signals, "host": host, "score": score,
            "registrable_domain": registrable}


if __name__ == "__main__":
    for u in ("http://paypa1-secure-login.com/verify-account",
              "https://www.github.com/microsoft/vscode",
              "http://bankofamerica.com.secure-login-portal.ru/account"):
        print(u, analyse_url(u)["signals"])
