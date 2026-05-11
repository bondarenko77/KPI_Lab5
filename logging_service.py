import requests
import socket
import uvicorn
import os
import time
from fastapi import FastAPI, Body

app = FastAPI()
CONSUL_HOST = os.getenv("CONSUL_HOST", "consul")
SERVICE_PORT = 8001

def get_my_ip():
    return socket.gethostbyname(socket.gethostname())

def register_in_consul():
    ip = get_my_ip()
    service_id = f"logging-service-{ip}"
    payload = {
        "Name": "logging-service",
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
                print(f"[LOGGING] Registered in Consul as {service_id}", flush=True)
                break
        except Exception as e:
            print(f"[LOGGING] Consul not ready: {e}, retrying...", flush=True)
            time.sleep(3)

@app.get("/health")
async def health():
    return {"status": "UP"}

@app.post("/log")
async def log_msg(data: dict = Body(...)):
    msg = data.get('msg')
    print(f"LOG: {msg}", flush=True)
    return {"status": "done"}

@app.on_event("startup")
def startup():
    register_in_consul()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=SERVICE_PORT)
