import hazelcast
import requests
import threading
import uvicorn
import socket
import sqlite3
import os
import time
from fastapi import FastAPI

app = FastAPI()
CONSUL_HOST = os.getenv("CONSUL_HOST", "consul")
SERVICE_PORT = 8002
DB_PATH = "/data/counter.db"

def init_db():
    os.makedirs("/data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS balance (
            id INTEGER PRIMARY KEY,
            value INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.execute("INSERT OR IGNORE INTO balance (id, value) VALUES (1, 0)")
    conn.commit()
    conn.close()
    print("[COUNTER] DB initialized", flush=True)

def get_balance():
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT value FROM balance WHERE id=1").fetchone()
    conn.close()
    return row[0] if row else 0

def increment_balance():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE balance SET value = value + 1 WHERE id=1")
    conn.commit()
    conn.close()

def register_in_consul():
    ip = socket.gethostbyname(socket.gethostname())
    service_id = f"counter-service-{ip}"
    payload = {
        "Name": "counter-service",
        "ID": service_id,
        "Address": ip,
        "Port": SERVICE_PORT,
        "Check": {
            "HTTP": f"http://{ip}:{SERVICE_PORT}/health",
            "Interval": "10s",
            "Timeout": "5s"
        }
    }
    while True:
        try:
            r = requests.put(
                f"http://{CONSUL_HOST}:8500/v1/agent/service/register",
                json=payload,
                timeout=3
            )
            if r.status_code == 200:
                print(f"[COUNTER] Registered in Consul as {service_id}", flush=True)
                break
        except Exception as e:
            print(f"[COUNTER] Consul not ready: {e}, retrying...", flush=True)
            time.sleep(3)

def worker():
    while True:
        try:
            hz = hazelcast.HazelcastClient(
                cluster_members=["hazelcast-node:5701"]
            )
            queue = hz.get_queue("counter_queue").blocking()
            print("[COUNTER] Connected to Hazelcast, waiting for messages...", flush=True)
            while True:
                msg = queue.take()
                increment_balance()
                bal = get_balance()
                print(f"[COUNTER] Processed '{msg}', balance={bal}", flush=True)
        except Exception as e:
            print(f"[COUNTER] Error: {e}, retrying in 3s...", flush=True)
            time.sleep(3)

@app.get("/health")
async def health():
    return {"status": "UP"}

@app.get("/value")
async def get_val():
    return {"balance": get_balance()}

@app.on_event("startup")
def startup():
    init_db()
    register_in_consul()
    threading.Thread(target=worker, daemon=True).start()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=SERVICE_PORT)
