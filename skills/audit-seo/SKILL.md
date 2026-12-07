---
name: audit-seo
description: Deep SEO audit of a website against Google's current guidance (Search Essentials, SEO Starter Guide, generative-AI guide) plus AI visibility beyond Google, using DataForSEO for crawl, rankings, backlinks, SERP/AI Overview and LLM-mention data. Walks a master checklist until every item has a status and evidence. Use for "SEO audit", "check my site's SEO", "AI search visibility". No paid tools? Use audit-seo-free.
---

# SEO Audit Agent (v2)

Deep SEO audit of a website against Google's current guidance, plus AI visibility beyond Google.
Walks every item of the master checklist until each one has a status and evidence.

**Checklist (single source of truth):** `references/MASTER-CHECKLIST.md` (next to this file)
Read it in full before Step 1. Never score from memory. If the checklist and this file disagree, the checklist wins.

## Trigger

`/audit-seo <url> [client-name] [market]`
- `market` = country + language of the client's buyers, e.g. `Italy/it`. Default: ask once if the domain's TLD/language doesn't make it obvious.

## Tools

- DataForSEO MCP: **only** `mcp__dataforseo__api_request` (method, path, data). Load it with ToolSearch `select:mcp__dataforseo__api_request`. Docs: `mcp__dataforseo__docs_search` with a docs URL when a parameter is unclear.
- Bash: curl (robots, sitemap, JSON-LD, PageSpeed Insights), python3 for parsing.
- Notion MCP for the report.
- Every DataForSEO response has `cost`. Add them up; report total cost at the end.

---

## Step 0 — Inputs and preflight

1. Set `URL`, `DOMAIN` (no protocol, no www), `CLIENT` (default DOMAIN), `DATE` (YYYY-MM-DD), `LOC` + `LANG` from market (DataForSEO `location_name` / `language_code`, e.g. `Italy` / `it`).
2. Balance check: `GET /v3/appendix/user_data` with `noAiMode: true` → output is large and gets saved to a file; read `tasks[0].result[0].money.balance` with python. **If balance < $2: stop**, tell the user the balance, and run only the free checks (Steps 3 + 7 on the homepage) if they say so.
3. `curl -s -o /dev/null -w "%{http_code}" URL`. Non-200 → stop: "Site unreachable (HTTP code)".
4. Create the working file `reports/<DOMAIN>-<DATE>.md` with one row per checklist item: `| ID | Status | Evidence | Fix | Severity |`, all Status empty. This file is the audit's memory; update it after every step.

## Step 1 — Discovery (parallel)

| Call | Path | Data |
|---|---|---|
| Traffic | `POST /v3/dataforseo_labs/google/domain_rank_overview/live` | `[{"target": DOMAIN, "location_name": LOC, "language_code": LANG}]` |
| Keywords | `POST /v3/dataforseo_labs/google/ranked_keywords/live` | + `"limit": 20, "order_by": ["keyword_data.keyword_info.search_volume,desc"]` |
| Top pages | `POST /v3/dataforseo_labs/google/relevant_pages/live` | + `"limit": 10` |
| Competitors | `POST /v3/dataforseo_labs/google/competitors_domain/live` | + `"limit": 10, "exclude_top_domains": true` |
| Stack | `POST /v3/domain_analytics/technologies/domain_technologies/live` | `[{"target": DOMAIN}]` |
| Backlinks | `POST /v3/backlinks/summary/live` | `[{"target": DOMAIN, "include_subdomains": true}]` |
| Crawl start | `POST /v3/on_page/task_post` | `[{"target": DOMAIN, "max_crawl_pages": 200, "load_resources": true, "enable_javascript": false, "validate_micromarkup": true, "check_spell": true}]` → keep task `id` |

Empty Labs data → "domain too new or not indexed", continue. Backlinks subscription error → mark H5 ⚠️ "no data", continue.

**Page sample** = homepage + top 10 from `relevant_pages` + main service/product pages from the nav (max 15). New sites without Labs data: homepage + nav pages.

## Step 2 — Crawl results

Poll `GET /v3/on_page/summary/{id}` until `crawl_progress = "finished"` (check every ~30 s with other work in between; crawls of 200 pages take 2–10 min). Then pull:

| Path | Feeds |
|---|---|
| `POST /v3/on_page/pages` `[{"id": ID, "limit": 1000}]` | A2, A6, A9, B3, D1, D2, D3, D9, D10 |
| `POST /v3/on_page/non_indexable` | A4, F2 |
| `POST /v3/on_page/duplicate_tags` (type `duplicate_title`, then `duplicate_description`) | B4, D1, D2 |
| `POST /v3/on_page/duplicate_content` (per sample URL) | B4, C8, H3 |
| `POST /v3/on_page/links` `[{"id": ID, "filters": ["dofollow","=",true], "limit": 1000}]` | B1, B2, B5, B6 |
| `POST /v3/on_page/microdata` (per sample URL) | D6, D7, D8 |
| `POST /v3/on_page/redirect_chains` | A9 |

Summary `page_metrics.checks` gives site-wide counts (broken links, no alt, duplicate titles, https) — use them for evidence numbers.

## Step 3 — Free technical checks (Bash)

```bash
curl -s -o /dev/null -w "%{http_code}" URL/robots.txt; curl -s URL/robots.txt          # A3, A7, F3
curl -s -o /dev/null -w "%{http_code}" URL/sitemap.xml; curl -s URL/sitemap.xml | head  # A7
curl -s -A "Mozilla/5.0" URL -o page.html  # JSON-LD: parse <script type="application/ld+json"> with python re+json → D6–D8 cross-check
curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=ENCODED_URL&strategy=mobile${PSI_KEY:+&key=$PSI_KEY}"  # E1–E3
```
Load the key first: `set -a; [ -f .env ] && . ./.env; set +a` (never echo it). Without a key Google returns 429 (shared quota, seen 2026-12-07) → use DataForSEO Lighthouse lab values for E1–E3, mark ⚠️ "lab only, no PSI key".
PageSpeed: read `loadingExperience.metrics` (field data, p75): `LARGEST_CONTENTFUL_PAINT_MS`, `INTERACTION_TO_NEXT_PAINT`, `CUMULATIVE_LAYOUT_SHIFT_SCORE` (÷100). No `loadingExperience` → "no field data, lab only" and use Lighthouse values with ⚠️. Run for homepage + 2 main sample pages. Save page.html in the scratchpad, not in the project.

## Step 4 — Rendering and Lighthouse

- `POST /v3/on_page/instant_pages` for each sample page twice: `enable_javascript: true` and `false`. Compare `plain_text_word_count` and internal link count. JS-on has > 30% more text or links → A5 ❌ (content needs JS). Also feeds H2.
- `POST /v3/on_page/lighthouse/live/json` `[{"url": URL, "for_mobile": true}]` (no `categories` → all categories, so agentic-browsing comes back if Lighthouse has it) for homepage + 1 key page → E4, E7, F6 (agentic browsing category if returned; if absent, judge F6 manually and say so).
- `POST /v3/on_page/page_screenshot` mobile for homepage → E4, E5, E6. Look at the image.

## Step 5 — Google SERP and AI Overviews

All with `"location_name": LOC, "language_code": LANG, "device": "mobile", "resolve_poisoned_results": true`.
- `POST /v3/serp/google/organic/live/advanced` keyword `site:DOMAIN` → A1. (No `udm=14` in any request: incompatible with `resolve_poisoned_results`.)
- Same endpoint for 5–10 money keywords (from ranked_keywords, or ask the user for new sites) with `"load_async_ai_overview": true`, `"depth": 20` → record rank, `ai_overview` present, DOMAIN in `ai_overview` `references` → F5. Note any `from_web` flags in `checks` (= poisoned SERP was repaired).

## Step 6 — AI beyond Google (I section)

- Locations: `GET /v3/ai_optimization/llm_mentions/locations_and_languages` once. **`chat_gpt` data is United States + English only**; `google` (AI Overviews) covers more markets. For a non-US client run `platform: "google"` with LOC/LANG, and `chat_gpt` only if they also sell in US English.
- `POST /v3/ai_optimization/llm_mentions/target_metrics/live` `[{"target": [{"domain": DOMAIN}], "location_name": LOC, "language_code": LANG, "platform": "google"}]` → I1. Add `{"keyword": BRAND, "search_scope": ["answer"]}` as a second target.
- `POST /v3/ai_optimization/llm_mentions/top_mentioned_pages/live` → I2. `top_mentioned_domains/live` with 3–5 buyer-question keywords → I3.
- LLM Responses live (`/v3/ai_optimization/chat_gpt/llm_responses/live`, `claude/…`, `gemini/…`, `perplexity/…`): 3 prompts in the client's language, e.g. "migliore [servizio] a [città]". Check model ids at `…/llm_responses/models` first. Record whether BRAND is named → I4.
- I5: check Google reviews count (`POST /v3/business_data/google/my_business_info/live` with brand + city, also feeds G1/G2) and search Reddit/forums via SERP `site:reddit.com BRAND`.

## Step 7 — Content read (C section)

For each sample page get the text (`POST /v3/on_page/content_parsing/live` `[{"url": PAGE}]`). Read it. For C1–C11 and H1, H4 write one line of evidence each: a quote or concrete example from the page, never a general impression. C1 test: "Could a competitor or an AI write this sentence without having done the work?" Yes for most of the page → ❌.

## Step 8 — Walk the checklist to the end

Go through the working file row by row, A1 → J.
- Every row gets ✅ / ❌ / ⚠️ / 👤 / N/A + evidence (measured value, count, URL, or quote).
- A row with missing data: go back and get it (rerun the call, try the docs). Only mark ⚠️ "no data: <reason>" after one real retry.
- Every ❌/⚠️ gets a fix of 1–2 specific sentences and an effort: Quick win (< 1h) / Half day / Full day / Ongoing.
- Severity comes from the checklist, never stronger. [H] items are never 🔴.
- **Completion gate:** count rows with a status = count of checklist rows. Not equal → continue. Do not write the report before the gate passes.
- Scores per the checklist "Scoring" section: Google score (sections A–H, [G] only) and AI-beyond-Google score (I).

## Step 9 — Report

**9a. Notion.** Search `SEO/GEO Audits` database (`notion-search`). Create a page (create the DB only if missing: Domain title, Client text, Audit Date date, SEO Score %, GEO Score %, Critical Issues number, Status select). Map: SEO Score = Google score, GEO Score = AI-beyond-Google score.

Page title `CLIENT | DOMAIN | DATE`. Content, in order:
1. Executive summary: Google score per section A–H + total, AI score, critical count, traffic, keywords, stack, DataForSEO cost.
2. **Questions for the client** (all 👤 items, e.g. "Is the site included in Search generative AI features in Search Console?").
3. 🔴 Fix today → 🟠 This week → 🟡 This sprint → 🟢 Backlog. Each: issue, found, fix, effort.
4. Full checklist table A–J (from the working file).
5. "Not recommended for Google" box: llms.txt, chunking, rewriting for AI, fake mentions, schema-for-AI (only if the client asked or has them).
6. Audit notes: data gaps, poisoned SERPs repaired, chat_gpt market limits.

Notion fails → the working file is the report; say so.

**9b. Terminal summary:**
```
SEO AUDIT — DOMAIN — DATE
Google score: X/Y (Z%)   [A x/y · B · C · D · E · F · G · H]
AI beyond Google: X/Y
Critical: N   Client questions: N   DataForSEO cost: $X.XX
Top 5: 🔴 … 🔴 … 🟠 … 🟠 … 🟡 …
Notion: <url>   File: <absolute path of working file>
```

## Rules

- Never invent data. Every status cites a value or quote.
- Never recommend what the checklist lists under "Do NOT recommend for Google" as a Google fix.
- Schema found by curl but missed by a tool → trust curl + microdata endpoint (v1 lesson: an extraction tool missed server-rendered Yoast JSON-LD on a WordPress site).
- Paid call fails → read the error, fix the request once. A second failure on the same call → ask the user before retrying.
- New lesson from a run (quirk, wrong param, false positive) → add it to the checklist or this file's Rules the same day, with the date.
