# SEO Audit: Claude Code skills, paid and free

Two Claude Code skills that audit a website against **what Google's own docs say today**, not
against SEO folklore. Both walk the same [master checklist](skills/audit-seo/references/MASTER-CHECKLIST.md)
and must give every item a status and evidence before they write the report.

| Skill | Cost | Needs | Adds |
|---|---|---|---|
| [`audit-seo-free`](skills/audit-seo-free/SKILL.md) | €0 | Python 3, Node, Google Chrome. Optional: free PageSpeed API key | Crawl, JS-render check, Lighthouse, Core Web Vitals, structured data, content review |
| [`audit-seo`](skills/audit-seo/SKILL.md) | DataForSEO pay-as-you-go | A [DataForSEO](https://dataforseo.com) balance, connected as an MCP server | All of the above, plus keyword rankings, backlinks, live Google SERPs with AI Overview citations, LLM-mention data |

Start with the free one. The paid one is worth it when you need ranking, backlink or AI-citation
numbers and the site owner can't give you Search Console access.

## Where the checklist comes from

Read in full on 7 Dec 2026, all from developers.google.com/search:
- Search Essentials and the technical requirements
- SEO Starter Guide
- Optimizing for generative AI features (AI Overviews, AI Mode)
- Creating helpful, reliable, people-first content
- Page experience and Core Web Vitals
- Controls for generative AI (Search Console setting, `Google-Extended`, `nosnippet`)
- The documentation changelog (FAQ and HowTo rich results removed)

Every check carries a tag:
- **[G]** Google says it. Counts toward the score.
- **[H]** Industry heuristic (title length, OG tags). Reported, never critical.
- **[AI]** ChatGPT, Perplexity, Claude. These don't run on Google's ranking, so they get their own score.

## What it does NOT tell you to do

Google's generative-AI guide says these don't help in Google Search, so the skills never recommend them as Google fixes:
llms.txt files, "chunking" content for AI, rewriting pages for AI, chasing fake mentions, schema "for AI".

Also removed compared with most audit templates:
- FAQ schema as a critical item. The FAQ rich result left Google Search on 7 May 2026.
- A minimum word count. Google: "there's no magical word count target".
- Question-style headings and 40–100-word answer blocks. That's chunking.
- E-E-A-T as a score. Google: it "isn't a specific ranking factor". Trust signals stay as checks (bylines, About page, real authors).

## Install

1. Copy `skills/audit-seo-free/` (and `skills/audit-seo/` for the checklist and the paid version) into your Claude Code skills folder.
2. Check the crawler: `python3 skills/audit-seo-free/scripts/seo_crawl.py --selftest`
3. Optional, for real-user Core Web Vitals: copy `.env.example` to `.env` and add a free PageSpeed Insights key
   (Google Cloud Console → enable "PageSpeed Insights API" → Credentials → Create API key). Without a key Google often answers 429; the skill then uses local Lighthouse lab data and says so.
4. Paid version only: connect the DataForSEO MCP server. Never put credentials in a file you commit.
5. Run: `/audit-seo-free https://example.com "Client name" Italy/it`

## The crawler on its own

```bash
python3 skills/audit-seo-free/scripts/seo_crawl.py https://example.com --max-pages 200 --render 5 --out crawl.json
```

Standard library only. Reads robots.txt and the sitemap, crawls same-host links politely (0.3 s delay),
and writes one JSON file: status codes, redirects, noindex/nosnippet, titles and descriptions (missing and duplicate),
H1s, canonicals (including ones pointing to another domain), hreflang, images without alt, broken internal links,
generic anchor text, JSON-LD types and invalid blocks, OG tags, exact duplicate content, stack hints.
`--render N` renders the first N pages in headless Chrome and compares words and links with the raw HTML,
which shows content that only exists after JavaScript runs.

## Honest limits

- The free variant can't see Google's index, rankings, backlinks or AI answers. It turns those into
  questions for the site owner, with where to look in Search Console.
- Content checks (originality, first-hand experience) are Claude's judgment. The skill must quote the page for each one.
- DataForSEO's LLM-mention data for ChatGPT covers the United States in English only.

MIT licensed. If an audit gets something wrong, open an issue.
