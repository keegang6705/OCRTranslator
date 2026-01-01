import json
import urllib.request
import urllib.error

def send_ai_request(url, key, payload, timeout=30, debug=False):
    data = json.dumps(payload).encode('utf-8')
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.loads(res.read().decode())
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        if debug: print(f"[ERROR] AI Request failed with {e.code}: {error_body}")
        else: print(f"[ERROR] AI Request failed with {e.code}")
        raise e
    except Exception as e:
        print(f"[ERROR] AI Request failed: {e}")
        raise e
