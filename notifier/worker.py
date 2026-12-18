import os
import time

import redis

STREAM = "ticket_events"
GROUP = "notifiers"

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://redis:6379/0"))

try:
    r.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
except redis.ResponseError:
    pass

print("notifier started, waiting for events...", flush=True)

while True:
    try:
        entries = r.xreadgroup(GROUP, "notifier-1", {STREAM: ">"}, count=10, block=2000)
        if entries:
            for _stream, messages in entries:
                for msg_id, fields in messages:
                    etype = fields.get(b"type", b"").decode()
                    data = fields.get(b"data", b"{}").decode()
                    print(f"[notifier] event={etype} data={data}", flush=True)
                    r.xack(STREAM, GROUP, msg_id)
    except Exception as e:
        print(f"[notifier] error: {e}", flush=True)
        time.sleep(1)