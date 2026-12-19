from discordrpc import RPC, Activity

import time
import logging

log = logging.getLogger(__name__)

class DiscordPresence:
    def __init__(self, client_id: str):
        self.last_update = 0.0
        self.last_title = None
        self.connect(client_id)

    def connect(self, client_id: str):
        while True:
            try:
                self.rpc = RPC(
                    app_id=client_id,
                    exit_if_discord_close=False,
                    exit_on_disconnect=False,
                    output=False
                )

                if self.rpc.connected:
                    log.info("connected to discord")
                    break

                log.warning("couldn't connect to discord, retrying...")
            except Exception:
                log.exception("encountered an exception while connecting to discord! retrying...")

            time.sleep(5)


    def clear(self):
        self.last_update = time.monotonic()
        self.last_title = None
        self.rpc.clear()

    def set_status(self, title_id: str, title: str | None, icon: str | None):
        self.last_update = time.monotonic()
        self.last_title = title_id
        self.rpc.set_activity(
            name=title or "Unknown app",
            state=title_id,
            details="Playing on PlayStation®5",
            act_type=Activity.Playing,
            large_image=icon or None,
            large_text=title
        )

    def disconnect(self):
        self.last_update = 0.0
        self.last_title = None
        self.rpc.disconnect()