#!/usr/bin/env python3
import os
import requests
import time
import logging
import json

from discordrpc import RPC, Activity
from dotenv import load_dotenv

# WARNING WARNING WARNING
# this is probably janky as hell (i dont ever use python idk why i decided to use it for this)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

overrides = {}
log = logging.getLogger("ps5-discord-rpc")
log.setLevel(logging.INFO)

def connect(app_id):
    while True:
        try:
            rpc = RPC(
                app_id,
                exit_if_discord_close=False,
                exit_on_disconnect=False,
                output=False
            )

            if rpc.connected:
                log.info("connected to discord")
            else:
                log.warning("failed to connect to discord, retrying later...")

            return rpc
        except Exception as e:
            log.exception("failed to initialize discord rpc, will retry in 5 seconds")
            time.sleep(5)

def fetch_metadata(title_id):
    # handle overrides for games that are not in prosperopatches, such
    # as GTA VI
    if title_id in overrides:
        return overrides.get(title_id)

    # uses https://prosperopatches.com for PS5 games and apps and https://orbispatches.com for PS4 stuff
    # 
    # title id prefixes are from https://www.psdevwiki.com/ps5/Title_ID#Internal_Title_IDs, maybe should
    # also filter out NPXS (system reserved)?
    if title_id.startswith(("ECAS", "ELAS", "ELJM", "PPSA")):
        url = f"https://prosperopatches.com/api/lookup?titleid={title_id}"
    else:
        url = f"https://orbispatches.com/api/lookup?titleid={title_id}"

    try:
        req = requests.get(url)
        req.raise_for_status()
        body = req.json()
    except (requests.RequestException, ValueError) as e:
        log.error("failed to fetch metadata for %s, %s returned an error", title_id, url, exc_info=True)
        return None

    if not body.get("success"):
        log.error("failed to fetch metadata for %s, %s returned an error: %s", title_id, url, body)
        return None
    
    return body.get("metadata")

def main():
    load_dotenv()

    client_id = os.getenv("CLIENT_ID")
    address = os.getenv("PS5_ADDRESS")
    port = os.getenv("PS5_PORT")

    if client_id is None:
        log.error("CLIENT_ID must be set! check .env.example or the readme for help.")
        return

    if address is None or port is None:
        log.error("PS5_ADDRESS and PS5_PORT must both be set! check .env.example or the readme for help.")
        return

    server = f"http://{address}:{port}/"
    users = os.getenv("PS5_USERNAME_LIST")

    if users:
        users = users.split(",")
        users = [user.strip() for user in users]
    else:
        users = []

    log.info("ps5-discord-rpc client - https://github.com/azurejelly/ps5-discord-rpc")
    log.info("will fetch status from %s", server)

    rpc = connect(client_id)
    last_sent = 0.0
    last_title_id = None
    fails = 0

    try:
        with open("resources/overrides.json") as f:
            global overrides
            overrides = json.load(f)
            log.info(f"found {len(overrides)} game override(s)")
    except json.JSONDecodeError:
        log.warning("failed to parse game overrides!", exc_info=True)
    except OSError:
        pass

    while True:
        try:
            req = requests.get(server, timeout=5)
            req.raise_for_status()
            body = req.json()
            fails = 0
        except Exception as e: # FUCK IT WE BALL
            log.exception("failed to fetch status from %s", server)
            fails += 1

            if fails >= 5 and last_title_id is not None:
                log.info("failed to obtain status 5 times in a row, assuming the PS5 has been turned off or something")
                last_title_id = None
                rpc.clear()

            time.sleep(1.5)
            continue

        user = body.get("user").get("name")
        allowed_user = not users or user in users

        title_id = body.get("title_id")
        should_force_refresh = title_id is not None and time.monotonic() - last_sent > 15

        if not allowed_user:
            if last_title_id is not None:
                last_title_id = None
                rpc.clear()
                log.info("cleared rpc as the current player (%s) is filtered out", user)

            time.sleep(1.5)
            continue

        # update rich presence if the title id has changed or if no updates have
        # been done in the past 15 seconds
        if title_id != last_title_id or should_force_refresh:
            if title_id is None:
                last_title_id = None
                rpc.clear()
                log.info("no longer playing anything")
            else:
                metadata = fetch_metadata(title_id)
                title = metadata.get("name") if metadata else None
                icon = metadata.get("icon") if metadata else None

                if title_id != last_title_id:
                    log.info("now playing (%s): %s - %s", user, title, title_id)

                if not metadata:
                    log.error("failed to fetch metadata for %s, showing a placeholder instead!", title_id)

                rpc.set_activity(
                    name=title or "Unknown app",
                    state=title_id,
                    details="Playing on PlayStation®5",
                    act_type=Activity.Playing,
                    large_image=icon or None,
                    large_text=title
                )

                last_sent = time.monotonic()
                last_title_id = title_id

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        log.warning("interrupted, exiting...")