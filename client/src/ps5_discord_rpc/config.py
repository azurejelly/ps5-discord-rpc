from pathlib import Path
from ps5_discord_rpc.utils import is_valid_url
from dotenv import load_dotenv
from os import getenv

import logging

load_dotenv(Path.cwd() / ".env")

CLIENT_ID = getenv("CLIENT_ID")
SERVER_URL = getenv("SERVER_URL")
USERS = [
    # remove leading/trailing whitespaces
    user.strip()

    # split the string by commas
    for user in getenv("PS5_USERNAME_LIST", "").split(",")

    # ignore empty strings
    if user.strip()
]

log = logging.getLogger(__name__)

def validate_cfg() -> bool:
    if not CLIENT_ID:
        log.critical("no discord client ID has been set. the client will now exit.")
        log.critical("please check your .env file!")
        return False

    if not SERVER_URL:
        log.critical("no server URL has been set. the client will now exit.")
        log.critical("please check your .env file!")
        return False

    if not is_valid_url(SERVER_URL):
        log.critical("the provided server URL is invalid: %s", SERVER_URL)
        log.critical("the client will now exit. please check your .env file!")
        return False

    return True
