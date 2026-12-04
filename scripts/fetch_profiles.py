"""Download official WC VII robot profiles for a reproducible data audit."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import re, subprocess, time

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data' / 'profiles'
CACHE.mkdir(parents=True, exist_ok=True)

def fetch(url):
    for attempt in range(3):
        try:
            return subprocess.check_output(['curl', '-fLsS', '--max-time', '35', url], text=True)
        except Exception:
            if attempt == 2: raise
            time.sleep(1 + attempt)

schedule = fetch('https://battlebots.com/fights/')
(ROOT / 'data' / 'schedule.html').write_text(schedule)
urls = sorted({x.rstrip('/')+'/' for x in re.findall(r'https://battlebots\.com/robot/[^"\s<>]+', schedule) if 'wcvii' in x.lower()})
print(f'{len(urls)} profile URLs', flush=True)
def download(url):
    path = CACHE / (url.rstrip('/').rsplit('/', 1)[-1] + '.html')
    if path.exists() and path.stat().st_size > 20000: return path.name
    path.write_text(fetch(url))
    return path.name
with ThreadPoolExecutor(max_workers=5) as pool:
    futures = {pool.submit(download, url): url for url in urls}
    for future in as_completed(futures):
        try: print('OK', future.result(), flush=True)
        except Exception as e: print('FAILED', futures[future], str(e), flush=True)
