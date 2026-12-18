import statistics
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
USERS = int(sys.argv[2]) if len(sys.argv) > 2 else 50
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 5

timings = []
errors = []
lock = threading.Lock()


def call(opener, path, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    start = time.perf_counter()
    try:
        with opener.open(BASE + path, data=body, timeout=30) as response:
            response.read()
            ok = response.status < 400
    except Exception as error:
        ok = False
        with lock:
            errors.append(f"{path}: {error}")
    with lock:
        timings.append(time.perf_counter() - start)
        if not ok and not errors:
            errors.append(path)


def user(number):
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    call(opener, "/auth/login", {"email": "demo@bridgebudget.com", "password": "Demo1234"})
    for round_number in range(ROUNDS):
        call(opener, "/dashboard/")
        call(opener, "/expenses/add", {
            "title": f"Load test {number}-{round_number}", "amount": "10",
            "expense_date": "2026-11-28", "category_id": "1", "payment_method": "cash", "note": "",
        })
        call(opener, "/expenses/")
        call(opener, "/budgets/")


threads = [threading.Thread(target=user, args=(number,)) for number in range(USERS)]
started = time.perf_counter()
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
duration = time.perf_counter() - started

timings.sort()
p95 = timings[int(len(timings) * 0.95) - 1]
print(f"Users: {USERS}, requests: {len(timings)}, duration: {duration:.1f} s")
print(f"Median: {statistics.median(timings):.3f} s, 95th percentile: {p95:.3f} s, max: {timings[-1]:.3f} s")
print(f"Errors: {len(errors)} ({len(errors) / len(timings) * 100:.2f}%)")
