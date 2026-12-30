"""Europe PMC REST search with a polite User-Agent and retries. Used by find_corrections.py and pick_sample.py."""
import json, time, urllib.request, urllib.parse, urllib.error
UA = {'User-Agent': 'second-look/0.1 (+https://github.com/jing-ny/second-look)'}
BASE = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'

WAITS = (10, 30, 60, 120, 240)

def get(params, tries=6, waits=WAITS, timeout=60):
    """One search request. Timeouts, dropped connections, 429 and 5xx are tried again, up to `tries` times in all,
    waiting longer each time (10, 30, 60, 120, 240 s); any other HTTP error is raised at once."""
    u = BASE + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=timeout))
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500 or i == tries - 1: raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if i == tries - 1: raise
        wait = waits[min(i, len(waits) - 1)]
        print(f'retry {i + 1} of {tries - 1} in {wait} s', flush=True)
        time.sleep(wait)
