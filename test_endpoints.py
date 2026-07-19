"""Quick smoke test - hit all major endpoints and report status."""
import urllib.request
import urllib.error
import json

urls = [
    "http://127.0.0.1:5000/",
    "http://127.0.0.1:5000/login",
    "http://127.0.0.1:5000/register",
    "http://127.0.0.1:5000/api/sales/daily-trend",
    "http://127.0.0.1:5000/api/sales/monthly-trend",
    "http://127.0.0.1:5000/api/sales/payment-breakdown",
    "http://127.0.0.1:5000/api/sales/top-stores",
    "http://127.0.0.1:5000/api/customers/segments",
    "http://127.0.0.1:5000/api/customers/rfm-summary",
    "http://127.0.0.1:5000/api/analytics/category-performance",
    "http://127.0.0.1:5000/api/analytics/store-performance",
]

print("=" * 60)
print("ENDPOINT SMOKE TEST")
print("=" * 60)

passed = 0
failed = 0
for url in urls:
    try:
        req = urllib.request.Request(url)
        resp = urllib.request.urlopen(req, timeout=10)
        code = resp.getcode()
        body = resp.read()
        size = len(body)
        status = "PASS" if code == 200 else f"WARN ({code})"
        if code == 200:
            passed += 1
        print(f"  {status}  {code}  {size:>7} bytes  {url}")
    except urllib.error.HTTPError as e:
        # redirects to login are expected for protected pages
        if e.code == 302:
            passed += 1
            print(f"  PASS  {e.code}  (redirect)     {url}")
        else:
            failed += 1
            print(f"  FAIL  {e.code}  {e.reason:>14}  {url}")
    except Exception as e:
        failed += 1
        print(f"  FAIL  ---  {str(e)[:30]:>14}  {url}")

print("=" * 60)
print(f"Results: {passed} passed, {failed} failed out of {len(urls)}")
print("=" * 60)
