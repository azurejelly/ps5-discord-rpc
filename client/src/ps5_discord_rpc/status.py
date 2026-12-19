import requests
import logging

log = logging.getLogger(__name__)

def fetch_status(server_url: str) -> dict | None:
    try:
        req = requests.get(server_url, timeout=5)
        req.raise_for_status()
        return req.json()
    except requests.RequestException:
        log.error("failed to fetch PS5 status. assuming it is powered off or unreachable.")
        return None
    except ValueError:
        log.error("could not parse the PS5 server response. either something is very wrong or you're fetching the wrong url!", exc_info=True)
        return None