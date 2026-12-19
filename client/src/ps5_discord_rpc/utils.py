from urllib.parse import urlparse

# See https://www.psdevwiki.com/ps5/Title_ID#Internal_Title_IDs for details
# on title ID prefixes

def is_prospero(title_id: str) -> bool:
    return title_id.startswith(("ECAS", "ELAS", "ELJM", "PPSA"))

def is_system_software(title_id: str) -> bool:
    return title_id.startswith("NPXS")

def is_valid_url(url: str) -> bool:
    val = urlparse(url)

    if val.scheme not in ("http", "https"):
        return False

    if not val.hostname:
        return False

    return True