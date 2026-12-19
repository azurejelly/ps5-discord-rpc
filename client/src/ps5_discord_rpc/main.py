from ps5_discord_rpc.config import validate_cfg, SERVER_URL, CLIENT_ID, USERS
from ps5_discord_rpc.status import fetch_status
from ps5_discord_rpc.metadata import load_overrides, get_metadata
from ps5_discord_rpc.discord import DiscordPresence

import logging
import time

log = logging.getLogger("ps5-discord-rpc")

def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        encoding="utf-8"
    )

    if not validate_cfg():
        return

    log.info("ps5-discord-rpc client - https://github.com/azurejelly/ps5-discord-rpc")
    log.info("will fetch status from %s", SERVER_URL)

    presence = DiscordPresence(CLIENT_ID)
    fails = 0

    load_overrides()

    try:
        while True:
            body = fetch_status(SERVER_URL)
            last_title = presence.last_title

            if body is None:
                fails += 1

                if fails >= 5 and last_title is not None:
                    log.info("the console appears to have gone offline, clearing status...")
                    presence.clear()

                time.sleep(1.5)
                continue

            fails = 0
            user = body.get("user", {}).get("name")

            if USERS and user not in USERS:
                if last_title is not None:
                    log.info("switched to a user that is filtered out, clearing status...")
                    presence.clear()

                time.sleep(1.5)
                continue

            title = body.get("title_id")
            should_force_refresh = (
                title is not None and
                time.monotonic() - presence.last_update > 15
            )

            if should_force_refresh or title != last_title:
                if title is None:
                    presence.clear()
                    log.info("game or app has been closed, clearing status...")
                else:
                    metadata = get_metadata(title)
                    name = metadata.get("name")
                    icon = metadata.get("icon")

                    if title != last_title:
                        log.info("%s is now playing %s (%s)", user, name, title)

                    presence.set_status(title, name, icon)
    except KeyboardInterrupt:
        print()
        log.warning("interrupted, exiting...")
    finally:
        presence.disconnect()
