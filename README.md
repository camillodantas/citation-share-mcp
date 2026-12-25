# citation-share-mcp

**Can AI search engines read your site — and would they cite it? Check in 30 seconds, free, no API key.**

An MCP server (Claude, Cursor, ChatGPT-compatible clients) plus a CLI and a GitHub Action for AI citation eligibility, built on the Citation Share™ measurement method by [Camillo Dantas](https://camillodantas.com) — SEO for AI (GEO) specialist, creator of Citation Share™ and LLM Seeding™, author of *SEO para Inteligências Artificiais*.

> Deterministic evidence only. No model guessing your score, no API key, no promise of ranking, citation or revenue.

## Try it now (no install)

```bash
git clone https://github.com/camillodantas/citation-share-mcp
cd citation-share-mcp
python3 scripts/audit_cli.py https://example.com
```

You get: which AI bots your `robots.txt` allows/blocks (OAI-SearchBot, Claude-SearchBot, PerplexityBot, GPTBot…), whether `/llms.txt` has a valid structure, JSON-LD/canonical/meta presence, and a prioritized fix list.

## Use it inside your AI assistant (MCP)

```json
{
  "mcpServers": {
    "citation-share": {
      "command": "python3",
      "args": ["-m", "citation_share_mcp.server"],
      "env": { "PYTHONPATH": "/path/to/citation-share-mcp/src" }
    }
  }
}
```

Then ask: *"Audit example.com for AI citation eligibility"* or *"Build a query fan-out map for GEO consultant in Portuguese"*.

### Tools
| Tool | What it does |
|---|---|
| `audit_ai_visibility` | Full eligibility audit: AI bots + llms.txt + JSON-LD/canonical/meta + priority fixes |
| `check_ai_crawler_access` | Per-bot robots.txt access (search vs training crawlers, specific rule beats wildcard) |
| `validate_llms_txt` | llms.txt structure: title, summary, sections, canonical links |
| `query_fan_out` | Deterministic Query Fan-Out™ subquery map in EN / PT / ES |
| `calculate_citation_share` | Citation Share™: unique cited URLs for your domain ÷ all unique cited URLs in the same answer set |

## Use it in CI (GitHub Action)

```yaml
- uses: camillodantas/citation-share-mcp@main
  with:
    url: https://example.com
    fail-on-blocked-search-bots: "true"
```

Fail the build when a deploy accidentally blocks the AI search bots that cite you.

## Why this exists

AI answers cite sources they can crawl, parse and trust. Most sites block the wrong bots, ship a broken `llms.txt`, or measure "visibility" with mentions that have no URL. This tool separates the three: **eligibility** (can they read you), **fan-out** (which subqueries decide the answer) and **Citation Share** (who actually got cited, with URLs).

Free browser checker: [checker.camillodantas.com](https://checker.camillodantas.com) · Method: [citationshare.org](https://citationshare.org) · Audit by the author: [camillodantas.com](https://camillodantas.com)

## Português

Servidor MCP gratuito, sem chave de API: audita se os robôs de busca por IA conseguem ler seu site, valida o `llms.txt`, monta o mapa de Query Fan-Out em PT/EN/ES e calcula o Citation Share a partir das URLs citadas. Evidência determinística, sem promessa de ranking ou citação. Autor: [Camillo Dantas](https://camillodantas.com.br).

## Español

Servidor MCP gratuito, sin clave de API: audita si los robots de búsqueda con IA pueden leer tu sitio, valida el `llms.txt`, crea el mapa de Query Fan-Out en ES/PT/EN y calcula el Citation Share desde las URL citadas. Evidencia determinística, sin promesa de ranking ni de citación.

## Development

```bash
python3 -m unittest discover -s tests -v   # zero dependencies, Python 3.10+
```

Issues and PRs welcome — especially new AI crawler user-agents with a primary source.
Proprietary — © 2026 Camillo Dantas. All rights reserved. See LICENSE; use requires prior written permission.
