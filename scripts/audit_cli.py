#!/usr/bin/env python3
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from citation_share_mcp.core import audit_site

p = argparse.ArgumentParser(description="AI citation eligibility audit (robots AI bots, llms.txt, JSON-LD).")
p.add_argument("url"); p.add_argument("--fail-on-blocked-search-bots", action="store_true")
a = p.parse_args()
out = audit_site(a.url)
print(json.dumps(out, ensure_ascii=False, indent=2))
blocked = out.get("robots", {}).get("search_bots_blocked", [])
if a.fail_on_blocked_search_bots and blocked:
    print(f"::error::AI search bots blocked: {', '.join(blocked)}", file=sys.stderr); raise SystemExit(1)
