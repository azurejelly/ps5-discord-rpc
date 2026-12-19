from ps5_discord_rpc.utils import is_prospero, is_system_software

import requests
import logging
import json

UNKNOWN = {
    "name": "Unknown app",
    "icon": None
}

SYSTEM_RESERVED = {
    "name": "System Software",
    "icon": None
}

cache = {}
log = logging.getLogger(__name__)

def load_overrides():
    try:
        with open("resources/overrides.json") as f:
            overrides = json.load(f)
            cache.update(overrides)
            log.info(f"loaded {len(overrides)} game override(s)")
    except json.JSONDecodeError:
        log.warning("failed to parse game overrides! please check for syntax errors.", exc_info=True)
    except OSError:
        log.warning("failed to open game overrides file!", exc_info=True)

def fetch_metadata(title_id: str):
    if is_prospero(title_id):
        url = f"https://prosperopatches.com/api/lookup?titleid={title_id}"
    else:
        url = f"https://orbispatches.com/api/lookup?titleid={title_id}"
    
    try:
        req = requests.get(url)
        req.raise_for_status()
        body = req.json()
    except (requests.RequestException, ValueError) as e:
        log.error("failed to fetch metadata for %s. if this persists, consider adding an override!", title_id)
        return None

    if not body.get("success"):
        log.error("failed to fetch metadata for %s. if this persists, consider adding an override!", title_id)
        return None

    metadata = body.get("metadata")
    cache[title_id] = metadata
    log.info("fetched and cached metadata for %s", title_id)

    return metadata

def is_metadata_cached(title_id: str) -> bool:
    return title_id in cache

def get_metadata(title_id: str) -> dict:
    if is_system_software(title_id):
        return SYSTEM_RESERVED
    
    if is_metadata_cached(title_id):
        return cache[title_id]
    
    log.info("metadata for %s not cached, fetching...", title_id)
    return fetch_metadata(title_id) or UNKNOWN