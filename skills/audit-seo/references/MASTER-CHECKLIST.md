# SEO Audit — Master Checklist (v2)

Built 2026-12-07 from Google Search Central docs (read in full that day):
- SEO Starter Guide — developers.google.com/search/docs/fundamentals/seo-starter-guide (updated 2026-12-01)
- Optimizing for generative AI — /search/docs/fundamentals/ai-optimization-guide
- Helpful, people-first content — /search/docs/fundamentals/creating-helpful-content
- Search Essentials + technical requirements — /search/docs/essentials, /essentials/technical
- Page experience — /search/docs/appearance/page-experience
- Gen-AI controls — /search/docs/fundamentals/gen-ai-controls
- Doc changelog — /search/updates (FAQ rich result gone 2026-05-07, HowTo gone)

The audit skill walks this list top to bottom. **Every item ends in one status, with evidence.** No item stays blank.

| Status | Meaning |
|---|---|
| ✅ PASS | Meets the condition. Evidence = the measured value. |
| ❌ FAIL | Does not meet it. Evidence + fix. |
| ⚠️ WARN | Partly meets it, or the data is thin. |
| 👤 CLIENT | Needs the client's access (Search Console, GBP). Goes into the "questions for client" list. |
| — N/A | Does not apply (e.g. no ecommerce). Say why in one line. |

**Source tag** on each item:
- **[G]** = Google states it in the docs above. Counts toward the score.
- **[H]** = industry heuristic, not Google. Report it, never mark it 🔴.
- **[AI]** = for ChatGPT / Perplexity / Claude. Google's guide does not cover these engines.

**Severity:** 🔴 blocks indexing or AI eligibility · 🟠 big missed chance · 🟡 adds up over time · 🟢 backlog.

**Page sample:** homepage + top 10 pages by traffic (Labs `relevant_pages`) + every main service/product page. Site-wide checks run on a crawl of up to 200 pages.

---

## A. Can Google find and index it? [G — Search Essentials]

| # | Check | How | Pass | If fail |
|---|---|---|---|---|
| A1 | Site is in the index | Search `site:domain` (SERP API, `resolve_poisoned_results: true`) | Results found for the main pages | 🔴 |
| A2 | Key pages return HTTP 200 | OnPage crawl `status_code` | All sampled pages 200, no 4xx/5xx in internal links | 🔴 key page, 🟠 others |
| A3 | robots.txt does not block Googlebot | curl `/robots.txt` | No `Disallow: /` for `*` or Googlebot; CSS/JS not blocked | 🔴 |
| A4 | No accidental `noindex` | OnPage `meta.robots` + `X-Robots-Tag` header | No noindex on pages meant to rank | 🔴 |
| A5 | Google sees what users see (JS) | OnPage instant_pages with JS **on** vs **off**: compare word count + links | Main text and links present without user action. Nothing key inside CSS `content:` | 🔴 if main text missing |
| A6 | Indexable content | Crawl `plain_text_word_count` > 0, supported file type | Each page has real visible text | 🔴 |
| A7 | Sitemap (optional per Google) | curl `/sitemap.xml` + `Sitemap:` line in robots.txt | Valid XML, lists only 200 + canonical URLs | 🟡 (Google: "not required") |
| A8 | Search Console verified | Ask client | Property verified, no manual actions, Page Indexing report reviewed | 👤 🟠 |
| A9 | HTTPS | Crawl `is_https` + HTTP→HTTPS redirect | All pages HTTPS | 🟠 |

## B. Site structure and links [G — Starter Guide]

| # | Check | How | Pass | If fail |
|---|---|---|---|---|
| B1 | Links are crawlable | Crawl: links are `<a href>`; flag JS-only navigation | Main nav + body links are real `<a href>` | 🔴 if nav is JS-only |
| B2 | Descriptive anchor text | OnPage `links` endpoint: count "click here / read more / here" | < 10% generic anchors | 🟡 |
| B3 | Descriptive URLs | Crawl URL list | Words, not random IDs | 🟢 |
| B4 | One URL per piece of content | OnPage `duplicate_content` + `duplicate_tags`; check canonical tags | Duplicates redirect or have `rel=canonical` | 🟡 (Google: "don't worry too much") |
| B5 | No broken internal links | Crawl `broken_links` | 0 | 🟠 |
| B6 | UGC / untrusted outbound links tagged | Check comments/forums for `rel=nofollow`/`ugc` | Present where users can post links | 🟡 |
| B7 | Language versions linked (if multilingual) | `hreflang` in crawl | Each language page points to the others + itself | 🟠 if multilingual and missing |

## C. Content quality — the biggest factor per Google [G — Helpful content + AI guide]

Scored by reading the sampled pages. Write one line of evidence per item (quote or example from the page).

| # | Check | Pass | If fail |
|---|---|---|---|
| C1 | **Non-commodity content** | Pages hold first-hand experience, own data, own opinion, cases. Not "7 tips" anyone could write or an AI could produce | 🟠 |
| C2 | Clear purpose per page | Visitor knows within 5 seconds what the page offers and for whom | 🟠 |
| C3 | Title / H1 summarise the page honestly | Descriptive, no clickbait or exaggeration | 🟡 |
| C4 | Easy to read | Paragraphs, sections, headings. No spelling/grammar errors | 🟡 |
| C5 | Up to date | No outdated prices, dates, offers. No fake "updated" dates without real changes | 🟠 |
| C6 | **Who** made it | Bylines where readers expect them, About page, real team/founder info. No fake authors or AI headshots | 🟠 |
| C7 | **How** it was made | Method shown where relevant (tests, sources, photos). AI use disclosed if substantial | 🟡 |
| C8 | No scaled / search-first content | No near-identical pages for each keyword or city. No pages made "for AI fan-out queries" | 🔴 if mass-produced (spam policy) |
| C9 | Real images and video | Own photos/video near relevant text. Stock-only = WARN | 🟡 |
| C10 | Uses the words customers use | Main terms appear in title, H1, alt text, link text. Check against Labs keyword list | 🟡 |
| C11 | YMYL accuracy (health, money, safety) | Facts match expert consensus, sources cited | 🔴 if YMYL and wrong |

## D. How the site looks in Search [G — Starter Guide, structured data docs]

| # | Check | How | Pass | If fail |
|---|---|---|---|---|
| D1 | Unique, descriptive `<title>` | Crawl + `duplicate_tags` | Present, unique per page, names the business + page topic | 🟠 missing/duplicate |
| D1h | Title length 30–60 chars | Crawl | In range | 🟢 **[H]** |
| D2 | Unique meta description | Crawl | Present, unique, summarises the page | 🟡 |
| D2h | Meta description 120–160 chars | Crawl | In range | 🟢 **[H]** |
| D3 | Image alt text | Crawl `no_image_alt` | Descriptive alt on content images | 🟡 |
| D4 | Images near relevant text, sharp | Visual check of sample pages | Yes | 🟢 |
| D5 | Video on its own page with text (if video) | Sample pages | Yes | 🟢 / N/A |
| D6 | Structured data **valid** where used | Parse JSON-LD (curl); cross-check validator.schema.org | No errors. Data matches visible content | 🟠 if invalid |
| D7 | Organization (+ LocalBusiness if local) schema | JSON-LD | Name, url, logo, sameAs | 🟡 — helps rich results, **not** AI visibility |
| D8 | Article / Breadcrumb / Product / Event schema where it fits | JSON-LD | Present on matching page types | 🟢 |
| D9 | Favicon | Crawl `no_favicon` | Present | 🟢 |
| D10 | OG tags for sharing | Crawl `social_media_tags` | og:title, og:description, og:image, not a placeholder domain | 🟢 **[H]** (social, not Google ranking) |

## E. Page experience [G — Page experience, Core Web Vitals]

Use **field data** (real users) first: PageSpeed Insights API (free, Google) → CrUX block. Lighthouse lab data only if no field data.

| # | Check | How | Pass | If fail |
|---|---|---|---|---|
| E1 | LCP | PSI field, mobile, p75 | ≤ 2.5 s | 🟠 2.5–4 s, 🔴 > 4 s |
| E2 | INP (replaced FID) | PSI field, mobile, p75 | ≤ 200 ms | 🟠 200–500, 🔴 > 500 |
| E3 | CLS | PSI field, mobile, p75 | ≤ 0.1 | 🟠 0.1–0.25, 🔴 > 0.25 |
| E4 | Works on mobile | Lighthouse mobile + screenshot | No horizontal scroll, readable text, tap targets OK | 🟠 |
| E5 | No intrusive interstitials | Mobile screenshot on load | No popup/cookie wall covering main content | 🟠 |
| E6 | Main content easy to tell apart | Screenshot | Ads/banners don't push content below the fold | 🟡 |
| E7 | Page weight / render-blocking | Lighthouse | < 3 MB, few render-blocking files | 🟢 **[H]** (feeds E1) |

## F. Google AI Overviews / AI Mode [G — AI optimization guide, gen-AI controls]

Google: "optimizing for generative AI search is still SEO". A–E above are the core work. These items only cover what's AI-specific.

| # | Check | How | Pass | If fail |
|---|---|---|---|---|
| F1 | Site **included** in Search generative AI features | Search Console setting | Not set to "Exclude" | 👤 🔴 if excluded by mistake |
| F2 | Pages can show a snippet | Crawl robots meta: `nosnippet`, `max-snippet:0`, wide `data-nosnippet` | None on pages meant for AI answers | 🔴 |
| F3 | `Google-Extended` decision is on purpose | robots.txt | Client knows: blocking it limits Gemini training/grounding, **not** AI Overviews | 🟢 note only |
| F4 | Generative AI performance report checked | Search Console | Client knows which queries bring AI traffic | 👤 🟡 |
| F5 | Cited in AI Overviews for target queries | SERP API advanced, `load_async_ai_overview: true`, `resolve_poisoned_results: true`, 5–10 money keywords | Domain appears in `ai_overview.references` for ≥ 1 | 🟡 (report, don't over-score) |
| F6 | Agent-friendly pages | Lighthouse agentic-browsing category + manual: forms labelled, buttons are real `<button>`, key info not image-only | Score ≥ 0.7 | 🟢 |

**Do NOT recommend for Google** (Google says these do nothing for Google Search): llms.txt, "chunking" content, rewriting text for AI, chasing fake mentions, adding schema "for AI".

## G. Local and ecommerce [G — AI guide, business details]

| # | Check | How | Pass | If fail |
|---|---|---|---|---|
| G1 | Google Business Profile complete (if local / physical location) | Business Data API `google/my_business_info` or manual | Claimed, category, hours, photos, website link, reviews answered | 🟠 |
| G2 | Name, address, phone same on site and GBP | Compare | Match | 🟡 |
| G3 | Merchant Center feed (if selling products) | Ask client | Active, no errors | 👤 🟠 / N/A |

## H. Spam-policy red flags [G — spam policies; apply to AI answers too]

Any hit = 🔴.

| # | Check | How |
|---|---|---|
| H1 | Keyword stuffing | Read sample pages; repeated term lists |
| H2 | Hidden text / cloaking | JS on vs off diff (A5); bot vs browser user-agent diff |
| H3 | Doorway / scaled pages | Crawl: many near-duplicate pages per city/keyword (C8) |
| H4 | Site reputation abuse | Third-party content hosted to ride the site's rank (e.g. coupon/casino sections) |
| H5 | Link spam | Backlinks API: paid-link patterns, spam score spikes |

## I. Beyond Google: ChatGPT, Perplexity, Claude [AI — not Google guidance]

These engines don't use Google's ranking. They lean on reviews, forums, comparisons and real mentions. Separate score; never mixed with the Google score.

| # | Check | How | Pass |
|---|---|---|---|
| I1 | Brand mentioned in AI answers | AI Optimization → LLM Mentions `target_metrics` (google + chat_gpt), brand + domain | Mentions > 0; trend from `historical` |
| I2 | Which pages AI cites | LLM Mentions `top_mentioned_pages` | Money pages appear, not only the homepage |
| I3 | Who AI cites instead | LLM Mentions `top_mentioned_domains` for 3–5 buyer questions | List competitors + review/forum sites to target |
| I4 | Answer to "best [service] in [city]" | LLM Responses live (ChatGPT, Claude, Gemini, Perplexity), 3 prompts | Brand named in ≥ 1 engine |
| I5 | Presence where buyers talk | Reviews (Google, Trustpilot), Reddit/forums, comparison posts | Real, recent reviews and mentions exist |

Check location/language support for the client's market (`llm_mentions/locations_and_languages`) before running I1–I3. **LLM Mentions `chat_gpt` = United States + English only** (DataForSEO docs, 2026-12-06). For an Italian client, I1–I3 use `platform: "google"` (AI Overviews); ChatGPT is covered only by I4 (LLM Responses, prompts in Italian).

## J. Domain context (no score)

Labs `domain_rank_overview` (traffic estimate), `ranked_keywords` (top 20), `competitors_domain` (top 3), `relevant_pages` (page sample); Backlinks `summary` (referring domains, spam score); Domain Analytics `technologies` (CMS, stack).

---

## Removed from v1 (outdated or wrong)

| v1 check | Why it's gone |
|---|---|
| G4 FAQ schema = 🔴 CRITICAL | FAQ rich result removed from Google Search 2026-05-07. Docs deleted. |
| HowTo schema (in G5) | Rich result no longer shown; docs removed. |
| F14 word count ≥ 500 | Google: "no magical word count target, minimum or maximum." Replaced by C1–C2. |
| G6 question-format headers / G7 40–100-word answer blocks | That is "chunking" / "rewriting for AI", which Google says isn't needed. Moved nowhere; I-section covers non-Google engines. |
| G9 E-E-A-T as a score | Google: "E-E-A-T isn't a ranking factor." Kept as trust items C6–C7. |
| Heading order / number of headings | Google: doesn't matter for Search. |
| FID | Replaced by INP in Core Web Vitals. |

## Scoring

- **Google score** = ✅ / (all [G] items that are not N/A or 👤). Report per section A–H.
- **AI-beyond-Google score** = ✅ / applicable I-items.
- [H] items are listed, never counted.
- 👤 items go into a "Questions for the client" list at the top of the report.
