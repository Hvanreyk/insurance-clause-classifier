
import time, re, hashlib, json
from urllib.parse import urljoin, urlparse
import requests, yaml
from bs4 import BeautifulSoup
from robotexclusionrulesparser import RobotExclusionRulesParser as RERP
from pathlib import Path

PDF = "application/pdf"

def load_cfg(path):
    with open(path, "r") as f: return yaml.safe_load(f)

def allowed(url, cfg, robots_cache):
    dom = urlparse(url).netloc
    if not any(dom.endswith(d) for d in cfg["allowed_domains"]): return False
    if dom not in robots_cache:
        rp = RERP(); robots_url = f"https://{dom}/robots.txt"
        try: rp.fetch(robots_url)
        except Exception: rp = None
        robots_cache[dom] = rp
    rp = robots_cache[dom]
    return True if (rp is None or rp.is_allowed(cfg.get("user_agent","*"), url)) else False

def matches_any(patterns, s): return any(re.search(p, s, re.I) for p in patterns)

def fetch(session, url):
    resp = session.get(url, timeout=20, allow_redirects=True); resp.raise_for_status(); return resp

def save_pdf(content, url, out_dir):
    h = hashlib.sha1(url.encode()).hexdigest()[:12]
    path = Path(out_dir)/f"{h}.pdf"; path.write_bytes(content)
    (Path(out_dir)/f"{h}.json").write_text(json.dumps({"url": url, "filename": path.name}, indent=2))
    return path

def crawl(cfg_path, out_dir):
    cfg = load_cfg(cfg_path)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    robots_cache, seen, q = {}, set(), list(cfg["seeds"])
    delay = 60.0 / max(1, cfg.get("rate_limit",{}).get("requests_per_minute",30))
    headers = {"User-Agent": cfg.get("user_agent","clause-classifier-pds-bot/0.1")}
    with requests.Session() as s:
        s.headers.update(headers)
        while q:
            url = q.pop(0)
            if url in seen: continue
            seen.add(url)
            if not allowed(url, cfg, robots_cache): continue
            try: r = fetch(s, url)
            except Exception: time.sleep(delay); continue
            ctype = r.headers.get("Content-Type","").split(";")[0].strip().lower()
            if ctype == PDF or url.lower().endswith(".pdf"):
                if matches_any(cfg["include_url_patterns"], url) and not matches_any(cfg["deny_url_patterns"], url):
                    save_pdf(r.content, url, out_dir)
                time.sleep(delay); continue
            if "html" in ctype:
                soup = BeautifulSoup(r.text, "lxml")
                for a in soup.find_all("a", href=True):
                    href = urljoin(url, a["href"])
                    if href.startswith(("mailto:","javascript:")): continue
                    if allowed(href, cfg, robots_cache) and matches_any(cfg["include_url_patterns"], href) and not matches_any(cfg["deny_url_patterns"], href):
                        q.append(href)
            time.sleep(delay)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    crawl(args.seeds, args.out)
