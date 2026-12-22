"""Deterministic GEO checks. No API key, no model call, no invented score."""
from __future__ import annotations
import ipaddress, re, socket
from collections import Counter
from urllib.parse import urlparse
from urllib.request import Request, urlopen

AI_BOTS = {
    "OAI-SearchBot": "ChatGPT Search", "ChatGPT-User": "ChatGPT browsing",
    "GPTBot": "OpenAI training", "Claude-SearchBot": "Claude Search",
    "Claude-User": "Claude browsing", "ClaudeBot": "Anthropic training",
    "PerplexityBot": "Perplexity", "Perplexity-User": "Perplexity browsing",
    "Google-Extended": "Gemini training control", "Applebot-Extended": "Apple Intelligence control",
    "CCBot": "Common Crawl", "meta-externalagent": "Meta AI",
}

def assert_public_url(url: str) -> str:
    if "://" not in url: url = "https://" + url
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Use a public http(s) URL.")
    host = p.hostname.lower()
    if host in ("localhost",) or host.endswith((".local", ".internal")):
        raise ValueError("Private/local hosts are blocked.")
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as e:
        raise ValueError(f"DNS lookup failed for {host}") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        # Block real internal ranges only; ip.is_private also flags CGNAT/benchmark
        # ranges used by some public resolvers, which would break legitimate audits.
        internal = [ipaddress.ip_network(n) for n in
                    ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8",
                     "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10")]
        if any(ip in net for net in internal):
            raise ValueError("Private/local hosts are blocked.")
    return url

def fetch_text(url: str, timeout: int = 12, limit: int = 600_000) -> tuple[int, str]:
    url = assert_public_url(url)
    req = Request(url, headers={"User-Agent": "citation-share-mcp/0.1 (+https://github.com/camillodantas/citation-share-mcp)",
                                "Accept-Encoding": "identity", "Accept": "text/html,text/plain,*/*"})
    last = None
    for _ in range(2):
        try:
            with urlopen(req, timeout=timeout) as r:  # noqa: S310 - public URL checked above
                return r.status, r.read(limit).decode("utf-8", "replace")
        except Exception as e:
            last = e
    raise last

def parse_robots(text: str) -> dict:
    """Return per-bot access for path / using the most specific matching group."""
    groups, agents, rules = [], [], []
    def flush():
        if agents: groups.append((list(agents), list(rules)))
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line: continue
        key, value = [x.strip() for x in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if rules: flush(); agents, rules = [], []
            agents.append(value)
        elif key in ("allow", "disallow") and agents:
            rules.append((key, value))
    flush()
    out = {}
    for bot, purpose in AI_BOTS.items():
        matched = [r for a, r in groups if any(x.lower() == bot.lower() for x in a)]
        star = [r for a, r in groups if "*" in a]
        chosen = matched[0] if matched else (star[0] if star else [])
        blocked = any(k == "disallow" and v in ("/", "/*") for k, v in chosen)
        allowed = any(k == "allow" and v in ("/", "/*") for k, v in chosen)
        out[bot] = {"purpose": purpose, "access_to_root": "blocked" if blocked and not allowed else "allowed",
                    "rule_source": "specific" if matched else ("wildcard" if star else "no rule (allowed by default)")}
    sitemaps = re.findall(r"(?im)^sitemap:\s*(\S+)", text)
    return {"bots": out, "sitemaps": sitemaps,
            "search_bots_blocked": [b for b, v in out.items() if v["access_to_root"] == "blocked" and "Search" in v["purpose"]]}

def validate_llms(text: str) -> dict:
    lines = [l.rstrip() for l in text.splitlines()]
    h1 = [l[2:].strip() for l in lines if l.startswith("# ")]
    links = re.findall(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", text)
    sections = [l[3:].strip() for l in lines if l.startswith("## ")]
    checks = {
        "has_h1_title": bool(h1), "has_summary_blockquote": any(l.startswith("> ") for l in lines),
        "has_sections": bool(sections), "has_absolute_links": bool(links),
        "link_count": len(links), "section_count": len(sections),
    }
    issues = []
    if not h1: issues.append("Missing '# Title' as the first heading.")
    if not checks["has_summary_blockquote"]: issues.append("Missing '> summary' blockquote after the title.")
    if not sections: issues.append("Missing '## Section' link lists.")
    if len(links) < 3: issues.append("Fewer than 3 absolute links; llms.txt should point to canonical pages.")
    return {"title": h1[0] if h1 else None, "sections": sections, "checks": checks, "issues": issues,
            "valid_structure": not issues}

def query_fan_out(topic: str, brand: str = "", language: str = "en") -> dict:
    topic, brand = topic.strip(), brand.strip()
    templates = {
        "en": ["What is {t}?", "Best {t} options compared", "How much does {t} cost?", "Who should hire/use {t}?",
               "{t} alternatives", "{t} reviews and evidence", "How to choose {t}", "{t} for small teams",
               "{t} for enterprise", "Common mistakes with {t}", "{b} vs competitors for {t}", "Is {b} trustworthy for {t}?"],
        "pt": ["O que é {t}?", "Melhores opções de {t} comparadas", "Quanto custa {t}?", "Quem deve contratar/usar {t}?",
               "Alternativas a {t}", "Avaliações e provas de {t}", "Como escolher {t}", "{t} para pequenas equipes",
               "{t} para grandes empresas", "Erros comuns em {t}", "{b} vs concorrentes em {t}", "{b} é confiável para {t}?"],
        "es": ["¿Qué es {t}?", "Mejores opciones de {t} comparadas", "¿Cuánto cuesta {t}?", "¿Quién debería contratar/usar {t}?",
               "Alternativas a {t}", "Reseñas y evidencia de {t}", "Cómo elegir {t}", "{t} para equipos pequeños",
               "{t} para grandes empresas", "Errores comunes con {t}", "{b} vs competidores en {t}", "¿{b} es confiable para {t}?"],
    }
    lang = language if language in templates else "en"
    qs = [x.format(t=topic, b=brand or topic) for x in templates[lang]]
    return {"topic": topic, "brand": brand or None, "language": lang, "subqueries": qs,
            "note": "Deterministic fan-out map. Measure citations per subquery; do not merge languages or intents."}

def citation_share(cited_urls: list[str], target_domain: str) -> dict:
    """Citation Share: unique attributable cited URLs for target / all unique cited URLs."""
    def norm(u): 
        p = urlparse(u if "://" in u else "https://" + u)
        return (p.hostname or "").lower().removeprefix("www."), p.path.rstrip("/") or "/"
    unique = {norm(u) for u in cited_urls if u.strip()}
    target = target_domain.lower().removeprefix("www.").strip("/")
    mine = {u for u in unique if u[0] == target or u[0].endswith("." + target)}
    domains = Counter(d for d, _ in unique)
    return {"target_domain": target, "unique_cited_urls": len(unique), "target_unique_urls": len(mine),
            "citation_share_percent": round(100 * len(mine) / len(unique), 2) if unique else None,
            "cited_domains": dict(domains.most_common()),
            "definition": "Unique cited URLs attributable to the target divided by all unique cited URLs in the same comparable answer set. Mentions without a URL are not citations."}

def audit_site(url: str) -> dict:
    base = assert_public_url(url)
    p = urlparse(base); origin = f"{p.scheme}://{p.hostname}" + (f":{p.port}" if p.port else "")
    result = {"url": base, "origin": origin}
    try:
        _, robots = fetch_text(origin + "/robots.txt"); result["robots"] = parse_robots(robots)
    except Exception as e: result["robots_error"] = str(e)
    try:
        _, llms = fetch_text(origin + "/llms.txt"); result["llms_txt"] = validate_llms(llms)
    except Exception as e: result["llms_txt"] = {"valid_structure": False, "issues": [f"Not fetched: {e}"]}
    try:
        _, html = fetch_text(base)
        result["homepage"] = {
            "has_json_ld": "application/ld+json" in html.lower(),
            "has_canonical": 'rel="canonical"' in html.lower() or "rel='canonical'" in html.lower(),
            "has_meta_description": 'name="description"' in html.lower(),
            "title": (re.search(r"(?is)<title[^>]*>(.*?)</title>", html).group(1).strip()[:200]
                      if re.search(r"(?is)<title[^>]*>(.*?)</title>", html) else None),
        }
    except Exception as e: result["homepage_error"] = str(e)
    fixes = []
    if result.get("robots", {}).get("search_bots_blocked"):
        fixes.append("Unblock AI search bots in robots.txt if you want to be cited: " + ", ".join(result["robots"]["search_bots_blocked"]))
    fixes += result.get("llms_txt", {}).get("issues", [])
    if result.get("homepage", {}).get("has_json_ld") is False:
        fixes.append("Add JSON-LD (Organization/Person + WebSite) so machines can resolve the entity.")
    result["priority_fixes"] = fixes
    result["note"] = "Eligibility audit only. It does not guarantee ranking, citation or revenue."
    return result
