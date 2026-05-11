import random
import requests
import hazelcast
import uvicorn
import time
import os
from fastapi import FastAPI

app = FastAPI()
CONSUL_HOST = os.getenv("CONSUL_HOST", "consul")

_queue = None

def get_hz_queue():
    global _queue
    if _queue is not None:
        return _queue
    while True:
        try:
            hz = hazelcast.HazelcastClient(
                cluster_members=["hazelcast-node:5701"]
            )
            _queue = hz.get_queue("counter_queue").blocking()
            print("[FACADE] Connected to Hazelcast", flush=True)
            return _queue
        except Exception as e:
            print(f"[FACADE] Hazelcast not ready: {e}, retrying...", flush=True)
            time.sleep(3)

def discover_service(name):
    try:
        r = requests.get(
            f"http://{CONSUL_HOST}:8500/v1/health/service/{name}?passing=true",
            timeout=3
        )
        services = r.json()
        if services:
            svc = random.choice(services)["Service"]
            return f"http://{svc['Address']}:{svc['Port']}"
    except Exception as e:
        print(f"[FACADE] Consul lookup failed: {e}", flush=True)
    return None

@app.post("/facade")
async def handle_post(msg: str):
    q = get_hz_queue()
    q.put(msg)
    print(f"[FACADE] '{msg}' added to queue", flush=True)

    url = discover_service("logging-service")
    if url:
        try:
            requests.post(f"{url}/log", json={"msg": msg}, timeout=3)
        except Exception as e:
            print(f"[FACADE] Logging error: {e}", flush=True)

    return {"status": "OK"}

@app.get("/facade")
async def handle_get():
    url = discover_service("counter-service")
    if url:
        try:
            return requests.get(f"{url}/value", timeout=3).json()
        except Exception as e:
            print(f"[FACADE] Counter unavailable: {e}", flush=True)
    return {"balance": None}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
