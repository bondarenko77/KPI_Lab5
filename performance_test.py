import requests
import time
import statistics

FACADE_URL = "http://localhost:8088/facade"
NUM_REQUESTS = 1000

def run_test(label):
    times = []
    errors = 0
    print(f"\n=== Тест: {label} ({NUM_REQUESTS} запитів) ===")
    start_total = time.time()
    for i in range(1, NUM_REQUESTS + 1):
        start = time.time()
        try:
            r = requests.post(f"{FACADE_URL}?msg=perf_{i}", timeout=5)
            if r.status_code == 200:
                times.append(time.time() - start)
            else:
                errors += 1
        except Exception:
            errors += 1
    total_time = time.time() - start_total
    print(f"Всього запитів:      {NUM_REQUESTS}")
    print(f"Успішних:            {NUM_REQUESTS - errors}")
    print(f"Помилок:             {errors}")
    print(f"Загальний час:       {total_time:.2f}s")
    print(f"Середній час запиту: {statistics.mean(times)*1000:.2f}ms")
    print(f"Мін час запиту:      {min(times)*1000:.2f}ms")
    print(f"Макс час запиту:     {max(times)*1000:.2f}ms")
    print(f"Медіана:             {statistics.median(times)*1000:.2f}ms")
    print(f"RPS:                 {NUM_REQUESTS/total_time:.2f}")

if __name__ == "__main__":
    run_test("Task 5 - Consul + Hazelcast MQ + SQLite")
