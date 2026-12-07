#!/usr/bin/env python3
"""Free SEO crawler for the audit-seo-free skill. Standard library only.

Crawls a site (same host), extracts what MASTER-CHECKLIST.md needs, writes one JSON file.
  python3 seo_crawl.py https://example.com --max-pages 200 --out report.json
  python3 seo_crawl.py --selftest
Optional JS check: --render 5 renders the first 5 pages with local headless Chrome
and compares visible words/links with the raw HTML (checklist A5).
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request, urllib.robotparser
from collections import Counter, defaultdict
from html.parser import HTMLParser

UA = "Mozilla/5.0 (compatible; seo-audit-free/2.0)"
GENERIC_ANCHORS = {"click here", "here", "read more", "more", "learn more", "link", "this", "qui", "clicca qui", "leggi di più", "scopri di più"}
CHROME_PATHS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chromium-browser"]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.d = {"title": "", "meta": {}, "canonical": None, "h1": [], "headings": 0, "hreflang": [],
                  "og": {}, "favicon": False, "lang": None, "img_total": 0, "img_no_alt": 0,
                  "links": [], "jsonld_raw": [], "scripts": []}
        self._stack, self._text, self._a, self._ld, self._h1 = [], [], None, None, None

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        self._stack.append(tag)
        if tag == "html": self.d["lang"] = a.get("lang")
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name.startswith("og:"): self.d["og"][name] = a.get("content", "")
            elif name: self.d["meta"][name] = a.get("content", "")
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if "canonical" in rel: self.d["canonical"] = a.get("href")
            if "icon" in rel: self.d["favicon"] = True
            if "alternate" in rel and a.get("hreflang"): self.d["hreflang"].append((a["hreflang"], a.get("href")))
        elif tag == "img":
            self.d["img_total"] += 1
            if not a.get("alt", "").strip(): self.d["img_no_alt"] += 1
        elif tag == "a" and "href" in a:
            self._a = {"href": a["href"], "rel": a.get("rel", ""), "text": []}
        elif tag == "script":
            if "ld+json" in a.get("type", ""): self._ld = []
            elif a.get("src"): self.d["scripts"].append(a["src"])
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.d["headings"] += 1
            if tag == "h1": self._h1 = []

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self._a["text"] = " ".join("".join(self._a["text"]).split())
            self.d["links"].append(self._a); self._a = None
        elif tag == "script" and self._ld is not None:
            self.d["jsonld_raw"].append("".join(self._ld)); self._ld = None
        elif tag == "h1" and self._h1 is not None:
            self.d["h1"].append(" ".join("".join(self._h1).split())); self._h1 = None
        while self._stack:
            if self._stack.pop() == tag: break

    def handle_data(self, data):
        if self._ld is not None: self._ld.append(data); return
        cur = self._stack[-1] if self._stack else ""
        if cur in ("script", "style", "noscript", "template"): return
        if cur == "title": self.d["title"] += data
        self._text.append(data)
        if self._a is not None: self._a["text"].append(data)
        if self._h1 is not None: self._h1.append(data)

    def result(self):
        d = self.d
        text = " ".join(" ".join(self._text).split())
        d["title"] = " ".join(d["title"].split())
        d["word_count"] = len(re.findall(r"\w+", text))
        d["text_hash"] = hashlib.md5(text.lower().encode()).hexdigest() if d["word_count"] > 50 else None
        types, invalid = [], 0
        for raw in d.pop("jsonld_raw"):
            try: data = json.loads(raw)
            except ValueError: invalid += 1; continue
            nodes = data if isinstance(data, list) else data.get("@graph", [data])
            for n in nodes:
                if isinstance(n, dict): types.append(n.get("@type"))
        d["schema_types"], d["schema_invalid_blocks"] = types, invalid
        return d


def parse_html(html):
    p = PageParser(); p.feed(html); p.close(); return p.result()


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(5_000_000)
            charset = r.headers.get_content_charset() or "utf-8"
            return {"status": r.status, "final_url": r.geturl(), "headers": dict(r.headers),
                    "body": body.decode(charset, "replace"), "bytes": len(body), "ms": int((time.time() - t) * 1000)}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "final_url": url, "headers": dict(e.headers or {}), "body": "", "bytes": 0, "ms": 0}
    except Exception as e:
        return {"status": 0, "final_url": url, "headers": {}, "body": "", "bytes": 0, "ms": 0, "error": str(e)[:200]}


def norm(url):
    u = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((u.scheme, u.netloc.lower(), u.path or "/", u.query, ""))


def chrome():
    for c in CHROME_PATHS:
        if os.path.exists(c) or shutil.which(c): return c


def render(url):
    c = chrome()
    if not c: return None
    try:
        out = subprocess.run([c, "--headless=new", "--disable-gpu", "--virtual-time-budget=8000", "--dump-dom", url],
                             capture_output=True, text=True, timeout=60)
        return out.stdout
    except Exception:
        return None


def site_files(base):
    root = f"{urllib.parse.urlsplit(base).scheme}://{urllib.parse.urlsplit(base).netloc}"
    r = fetch(root + "/robots.txt")
    rob = {"status": r["status"], "text": r["body"][:5000]}
    groups, cur = defaultdict(list), []
    for line in r["body"].splitlines():
        line = line.split("#")[0].strip()
        if ":" not in line: continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not cur or groups[cur[-1]]: cur = []
            cur.append(v.lower()); groups[v.lower()]
        elif k in ("disallow", "allow"):
            for ua in cur: groups[ua].append((k, v))
    rob["blocks_all"] = {ua: ("disallow", "/") in rules for ua, rules in groups.items() if ua in ("*", "googlebot", "google-extended")}
    rob["sitemaps"] = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", r["body"])
    sm_urls, sm_status = [], {}
    for sm in (rob["sitemaps"] or [root + "/sitemap.xml"])[:3]:
        s = fetch(sm); sm_status[sm] = s["status"]
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", s["body"])
        if "<sitemapindex" in s["body"]:
            for child in locs[:10]:
                c = fetch(child); sm_status[child] = c["status"]
                sm_urls += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", c["body"])
        else:
            sm_urls += locs
    return root, rob, {"status": sm_status, "url_count": len(sm_urls), "urls": sm_urls[:2000]}


def crawl(start, max_pages, delay, render_n):
    root, robots, sitemap = site_files(start)
    host = urllib.parse.urlsplit(root).netloc.lower()
    hosts = {host, host[4:] if host.startswith("www.") else "www." + host}
    queue, seen, pages, redirects = [norm(start)], {norm(start)}, {}, {}
    for u in sitemap["urls"][:max_pages]:
        if urllib.parse.urlsplit(u).netloc.lower() in hosts and norm(u) not in seen:
            seen.add(norm(u)); queue.append(norm(u))
    while queue and len(pages) < max_pages:
        asked = queue.pop(0)
        r = fetch(asked)
        url = norm(r["final_url"])
        if url != asked:
            redirects[asked] = url
            if url in pages: continue  # same page reached by redirect: count once
            seen.add(url)
        ctype = r["headers"].get("Content-Type", r["headers"].get("content-type", ""))
        page = {"status": r["status"], "final_url": r["final_url"], "redirected": url != asked,
                "ms": r["ms"], "bytes": r["bytes"], "content_type": ctype, "error": r.get("error"),
                "x_robots_tag": r["headers"].get("X-Robots-Tag") or r["headers"].get("x-robots-tag")}
        if r["status"] == 200 and "html" in ctype:
            page.update(parse_html(r["body"]))
            for l in page["links"]:
                href = urllib.parse.urljoin(r["final_url"], l["href"])
                l["abs"] = norm(href) if href.startswith("http") else None
                l["internal"] = bool(l["abs"]) and urllib.parse.urlsplit(href).netloc.lower() in hosts
                if l["internal"] and l["abs"] not in seen and not re.search(r"\.(pdf|jpe?g|png|gif|webp|svg|zip|mp4)$", l["abs"], re.I):
                    seen.add(l["abs"]); queue.append(l["abs"])
        pages[url] = page
        time.sleep(delay)
    for i, url in enumerate([u for u, p in pages.items() if p.get("word_count") is not None][:render_n]):
        html = render(url)
        if html:
            rd = parse_html(html)
            raw = pages[url]
            raw["rendered"] = {"word_count": rd["word_count"], "links": len(rd["links"]), "h1": rd["h1"], "title": rd["title"],
                               "schema_types": rd["schema_types"]}
    return summarize(root, robots, sitemap, pages, queue, redirects)


def summarize(root, robots, sitemap, pages, left, redirects=None):
    html = {u: p for u, p in pages.items() if p.get("word_count") is not None}
    titles = Counter(p["title"] for p in html.values() if p["title"])
    descs = Counter(p["meta"].get("description", "") for p in html.values() if p["meta"].get("description"))
    hashes = Counter(p["text_hash"] for p in html.values() if p["text_hash"])
    links = [l for p in html.values() for l in p["links"] if l.get("internal")]
    status = {u: p["status"] for u, p in pages.items()}
    broken = sorted({(src, l["abs"], status[l["abs"]]) for src, p in html.items() for l in p["links"]
                     if l.get("internal") and l["abs"] in status and status[l["abs"]] >= 400})
    def robots_meta(p): return (p["meta"].get("robots", "") + " " + p["meta"].get("googlebot", "") + " " + (p.get("x_robots_tag") or "")).lower()
    js_gap = {u: {"raw_words": p["word_count"], "rendered_words": p["rendered"]["word_count"],
                  "raw_links": len(p["links"]), "rendered_links": p["rendered"]["links"]}
              for u, p in html.items() if "rendered" in p}
    stack = sorted({m for p in html.values() for m in ([p["meta"].get("generator")] if p["meta"].get("generator") else [])}
                   | {k for p in html.values() for s in p["scripts"] for k, pat in
                      (("Google Tag Manager", "googletagmanager"), ("GA4/gtag", "gtag/js"), ("Meta Pixel", "fbevents"),
                       ("WordPress", "wp-content"), ("Shopify", "cdn.shopify"), ("Wix", "wixstatic"), ("Next.js", "_next/"),
                       ("Vercel", "_vercel"), ("Elementor", "elementor"), ("Cookiebot", "cookiebot"), ("Iubenda", "iubenda"))
                      if pat in s})
    return {
        "root": root, "crawled": len(pages), "html_pages": len(html), "not_crawled_queue": len(left),
        "robots": robots, "sitemap": {k: v for k, v in sitemap.items() if k != "urls"},
        "sitemap_urls_not_200": [u for u in sitemap["urls"] if norm(u) in status and status[norm(u)] != 200][:50],
        "status_counts": Counter(str(s) for s in status.values()),
        "non_200": {u: s for u, s in status.items() if s != 200},
        "redirects": dict(list((redirects or {}).items())[:50]),
        "not_https": [u for u in pages if not u.startswith("https://")],
        "noindex": [u for u, p in html.items() if "noindex" in robots_meta(p)],
        "nosnippet": [u for u, p in html.items() if re.search(r"nosnippet|max-snippet\s*:\s*0", robots_meta(p))],
        "missing_title": [u for u, p in html.items() if not p["title"]],
        "duplicate_titles": {t: [u for u, p in html.items() if p["title"] == t] for t, n in titles.items() if n > 1},
        "missing_description": [u for u, p in html.items() if not p["meta"].get("description")],
        "duplicate_descriptions": {d[:80]: [u for u, p in html.items() if p["meta"].get("description") == d] for d, n in descs.items() if n > 1},
        "h1_issues": {u: len(p["h1"]) for u, p in html.items() if len(p["h1"]) != 1},
        "duplicate_content": [[u for u, p in html.items() if p["text_hash"] == h] for h, n in hashes.items() if n > 1],
        "canonical_other": {u: p["canonical"] for u, p in html.items() if p["canonical"] and norm(urllib.parse.urljoin(u, p["canonical"])) != u},
        "no_canonical": [u for u, p in html.items() if not p["canonical"]],
        "images": {"total": sum(p["img_total"] for p in html.values()), "no_alt": sum(p["img_no_alt"] for p in html.values()),
                   "pages_with_no_alt": [u for u, p in html.items() if p["img_no_alt"]][:50]},
        "broken_internal_links": [{"from": a, "to": b, "status": s} for a, b, s in broken][:100],
        "generic_anchor_ratio": round(sum(1 for l in links if l["text"].lower() in GENERIC_ANCHORS) / max(len(links), 1), 3),
        "empty_anchor_links": sum(1 for l in links if not l["text"]),
        "hreflang_pages": sum(1 for p in html.values() if p["hreflang"]),
        "langs": Counter(p["lang"] or "none" for p in html.values()),
        "no_favicon_home": not next(iter(html.values()), {}).get("favicon", True),
        "og_missing": [u for u, p in html.items() if not all(k in p["og"] for k in ("og:title", "og:description", "og:image"))][:50],
        "schema_types": Counter(str(t) for p in html.values() for t in p["schema_types"]),
        "schema_invalid": {u: p["schema_invalid_blocks"] for u, p in html.items() if p["schema_invalid_blocks"]},
        "js_render_gap": js_gap,
        "stack_hints": stack,
        "slow_pages_over_2s_ttfb_plus_download": {u: p["ms"] for u, p in pages.items() if p["ms"] > 2000},
        "pages": {u: {k: p.get(k) for k in ("status", "title", "word_count", "h1", "canonical", "lang", "schema_types", "ms")}
                  | {"description": p.get("meta", {}).get("description"), "internal_links": sum(1 for l in p.get("links", []) if l.get("internal"))}
                  for u, p in pages.items()},
    }


def selftest():
    html = """<html lang="it"><head><title> Corso di cucina | Acme </title>
    <meta name="description" content="Impara a cucinare"><meta name="robots" content="index,max-snippet:-1">
    <link rel="canonical" href="https://x.it/"><link rel="icon" href="/f.ico">
    <link rel="alternate" hreflang="en" href="https://x.it/en/"><meta property="og:title" content="T">
    <script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"Organization"},{"@type":"WebSite"}]}</script>
    <script type="application/ld+json">{bad json</script><script src="https://www.googletagmanager.com/gtm.js"></script>
    <style>.a{}</style></head><body><h1>Corso <b>online</b></h1><h2>Perché</h2>
    <p>Testo della pagina.</p><img src="a.jpg"><img src="b.jpg" alt="foto">
    <a href="/prezzi">Prezzi corsi</a><a href="https://other.com" rel="nofollow">clicca qui</a></body></html>"""
    d = parse_html(html)
    assert d["title"] == "Corso di cucina | Acme", d["title"]
    assert d["meta"]["description"] == "Impara a cucinare"
    assert d["canonical"] == "https://x.it/" and d["favicon"] and d["lang"] == "it"
    assert d["h1"] == ["Corso online"] and d["headings"] == 2
    assert d["hreflang"] == [("en", "https://x.it/en/")] and d["og"]["og:title"] == "T"
    assert d["schema_types"] == ["Organization", "WebSite"] and d["schema_invalid_blocks"] == 1
    assert d["img_total"] == 2 and d["img_no_alt"] == 1
    assert [l["text"] for l in d["links"]] == ["Prezzi corsi", "clicca qui"]
    assert "gtm.js" in d["scripts"][0] and d["word_count"] > 5
    s = summarize("https://x.it", {"status": 200}, {"url_count": 0, "status": {}, "urls": []},
                  {"https://x.it/": {**d, "status": 200, "final_url": "https://x.it/", "redirected": False, "ms": 100, "bytes": 1,
                                     "x_robots_tag": None,
                                     "links": [{**l, "abs": a, "internal": i} for l, (a, i) in
                                               zip(d["links"], [("https://x.it/prezzi", True), ("https://other.com/", False)])]}}, [])
    assert s["generic_anchor_ratio"] == 0 and s["noindex"] == [] and s["stack_hints"] == ["Google Tag Manager"]
    print("selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", nargs="?")
    ap.add_argument("--max-pages", type=int, default=200)
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between requests (be polite)")
    ap.add_argument("--render", type=int, default=0, help="render first N pages with headless Chrome (JS check)")
    ap.add_argument("--out", default="seo_crawl.json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: selftest(); sys.exit()
    if not a.url: ap.error("url required")
    res = crawl(a.url, a.max_pages, a.delay, a.render)
    json.dump(res, open(a.out, "w"), indent=1, ensure_ascii=False, default=list)
    print(f"crawled {res['crawled']} ({res['html_pages']} html) → {a.out}")
    print(json.dumps({k: res[k] for k in ("status_counts", "robots", "sitemap", "schema_types", "stack_hints")}, default=list)[:1500])
