---
name: audit-seo-free
description: Free SEO audit of a website against Google's current guidance (Search Essentials, SEO Starter Guide, generative-AI guide), with no paid APIs. Crawls the site with a stdlib Python script, runs Lighthouse locally, reads Core Web Vitals field data from the free PageSpeed API, and walks a master checklist until every item has a status and evidence. Use when the user says "free SEO audit", "audit without DataForSEO", "SEO check", or gives a URL and has no paid SEO tool.
---

# SEO Audit — free variant

Same master checklist as the paid `audit-seo`, same rules: every item ends with a status and evidence.
What paid APIs gave (keyword rankings, traffic estimates, backlinks, AI-citation data) comes from the
**site owner's own Search Console** instead, or from manual checks the user does in 2 minutes.

**Cost: €0.** Needs: Python 3, Node (for `npx lighthouse`), Google Chrome installed.
Optional: a free PageSpeed Insights API key (`PSI_KEY`), a Tavily free-tier key for mention search.

## Files

- `MASTER-CHECKLIST.md` — the checklist (single source of truth). Read it in full first. Path: `../audit-seo/references/MASTER-CHECKLIST.md` in this repo.
- `scripts/seo_crawl.py` — the crawler. Run `python3 scripts/seo_crawl.py --selftest` once to check it works.

## Trigger

`/audit-seo-free <url> [client-name] [market]` — market = country/language of buyers, e.g. `Italy/it`.

## Step 0 — Setup

1. `curl -s -o /dev/null -w "%{http_code}" URL` → non-200 after redirects: stop.
2. Copy the checklist rows into a working file `reports/<domain>-<date>.md`: `| ID | Status | Evidence | Fix | Severity |`. Update it after every step.
3. Load the PSI key if there is one: `set -a; [ -f .env ] && . ./.env; set +a`. Never print it.

## Step 1 — Crawl (A, B, D, H3 and part of F)

```bash
python3 scripts/seo_crawl.py URL --max-pages 200 --render 5 --out crawl.json
```

What each output field feeds:

| Field | Checklist |
|---|---|
| `robots.blocks_all`, `robots.text` (Google-Extended line) | A3, F3 |
| `status_counts`, `non_200`, `broken_internal_links` | A2, B5 |
| `noindex` | A4 |
| `js_render_gap` (raw vs Chrome-rendered words/links; > 30% more when rendered = content needs JS) | A5, H2 |
| `pages[*].word_count` | A6 (> 0), C reading list |
| `sitemap`, `sitemap_urls_not_200` | A7 |
| `not_https`, `redirects` | A9 |
| `generic_anchor_ratio`, `empty_anchor_links` | B1, B2 |
| `duplicate_content`, `canonical_other`, `no_canonical` | B4, C8, H3 |
| `hreflang_pages`, `langs` | B7 |
| `missing_title`, `duplicate_titles`, `missing_description`, `duplicate_descriptions`, `h1_issues` | D1, D2 |
| `images.no_alt` | D3 |
| `schema_types`, `schema_invalid` | D6, D7, D8 |
| `no_favicon_home`, `og_missing` | D9, D10 |
| `nosnippet` | F2 |
| `stack_hints` | J |

`canonical_other` pointing to **another domain** (e.g. an old domain) = 🔴: it tells Google to index a different site.
`js_render_gap` only covers the first N pages; say how many were checked.

## Step 2 — Speed and mobile (E, F6)

```bash
# Field data (real users, p75). Free key: console.cloud.google.com → enable "PageSpeed Insights API" → Credentials → API key.
curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=ENCODED_URL&strategy=mobile${PSI_KEY:+&key=$PSI_KEY}"
# Lab data, runs on this machine, no key needed:
npx -y lighthouse@12.8.2 URL --form-factor=mobile --output=json --output-path=lh.json --chrome-flags="--headless=new" --quiet
# Mobile screenshot for E4–E6:
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --screenshot=mobile.png --window-size=390,844 --hide-scrollbars URL
```

- PSI: `loadingExperience.metrics` → `LARGEST_CONTENTFUL_PAINT_MS`, `INTERACTION_TO_NEXT_PAINT`, `CUMULATIVE_LAYOUT_SHIFT_SCORE` (÷100). PSI without a key often returns 429 → use Lighthouse and mark E1–E3 ⚠️ "lab only".
- Lighthouse: `audits.largest-contentful-paint`, `cumulative-layout-shift`, `total-blocking-time` (lab stand-in for INP), `total-byte-weight`, `categories.*.score`.
- Run Lighthouse on the homepage + 2 key pages. Look at the screenshot: popup over content (E5), main content visible (E6).
- F6: Lighthouse 12 has no agentic-browsing category. Judge from accessibility score + check that buttons are `<button>`, forms have labels.

## Step 3 — Content read (C, H1, H4)

Read the visible text of the homepage + up to 10 key pages (`curl` the HTML, or the rendered DOM: Chrome `--dump-dom`).
For C1–C11 write one line of evidence each: a quote or concrete example, never a general impression.
C1 test: "Could a competitor or an AI write this without having done the work?" Yes for most of the page → ❌.

## Step 4 — Mentions beyond the site (I5, H5 partial)

If Tavily is connected (free tier): search `"BRAND"` with `include_domains` reddit.com, trustpilot.com, and the main review/forum sites of the market; and `"BRAND" review` / `"BRAND" opinioni`. Count real mentions, note dates. Without Tavily → 👤.

## Step 5 — What only the owner can see (marked 👤)

The free variant can't query Google's index or AI answers directly. These go to the **Questions for the client** list, each with the exact place to look:

| Item | Where (free) |
|---|---|
| A1 indexed | Google: `site:domain.com`, or Search Console → Pages |
| A8 Search Console, manual actions | Search Console → Security & Manual actions |
| F1 AI features included | Search Console → Settings → Search generative AI features |
| F4, F5 AI Overviews traffic and citations | Search Console → Generative AI performance report |
| G1–G2 Business Profile | business.google.com |
| I1–I4 AI answers | Ask 3 buyer questions in ChatGPT, Perplexity, Gemini (free accounts), in the market language. Write the prompts for the user, ready to paste: "migliore [servizio] a [città]", "[servizio] [città] opinioni", "alternative a [competitor]". Record if the brand is named and which sites are cited. |
| J traffic, keywords | Search Console → Performance (queries, pages, 3 months) |
| J backlinks | Search Console → Links |

If the user pastes these results back, fill the rows and rescore.

## Step 6 — Walk the checklist to the end

Row by row, A1 → J. Every row: ✅ / ❌ / ⚠️ / 👤 / N/A + evidence. Missing data → one real retry, then ⚠️ "no data: reason".
Every ❌/⚠️ gets a 1–2 sentence fix + effort (Quick win < 1h / Half day / Full day / Ongoing). Severity from the checklist, never stronger; [H] items never 🔴.
**Completion gate:** rows with a status = rows in the checklist. Not equal → keep going. No report before the gate passes.
Score as the checklist says; 👤 items are excluded from the score and listed instead.

## Step 7 — Report

Markdown report in `reports/<domain>-<date>.md` (Notion page too, if connected):
1. Summary: Google score per section A–H + total, critical count, pages crawled, how many pages had JS checked, "free variant: no ranking/backlink data".
2. Questions for the client (all 👤 rows with where-to-look).
3. 🔴 Fix today → 🟠 This week → 🟡 This sprint → 🟢 Backlog: issue, found, fix, effort.
4. Full checklist table.

Terminal:
```
FREE SEO AUDIT — DOMAIN — DATE
Google score: X/Y (Z%)  [A · B · C · D · E · F · G · H]
Critical: N   Client questions: N   Pages crawled: N   Cost: €0
Top 5: 🔴 … 🔴 … 🟠 … 🟠 … 🟡 …
Report: <path>
```

## Rules

- Never invent data. Every status cites a value, count, URL or quote.
- Don't recommend llms.txt, content "chunking", rewriting for AI, fake mentions, or schema "for AI" as Google fixes — Google's AI guide says they do nothing for Google Search.
- Be polite to the site: keep `--delay` ≥ 0.3 s and `--max-pages` ≤ 500.
- No traffic, keyword or backlink numbers without Search Console data. Say "not available in the free variant" instead.
