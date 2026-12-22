"""Minimal MCP stdio server (JSON-RPC). Zero dependencies."""
from __future__ import annotations
import json, sys
from .core import audit_site, citation_share, fetch_text, parse_robots, query_fan_out, validate_llms
from urllib.parse import urlparse

TOOLS = [
 {"name":"audit_ai_visibility","description":"Audit a public site for AI citation eligibility: robots.txt AI bots, llms.txt structure, JSON-LD/canonical/meta. Evidence only, no guarantee.",
  "inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
 {"name":"check_ai_crawler_access","description":"Check which AI search/training crawlers robots.txt allows or blocks at the root.",
  "inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
 {"name":"validate_llms_txt","description":"Validate /llms.txt structure (title, summary, sections, canonical links).",
  "inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
 {"name":"query_fan_out","description":"Build a deterministic Query Fan-Out map (EN/PT/ES) to measure AI citations per subquery.",
  "inputSchema":{"type":"object","properties":{"topic":{"type":"string"},"brand":{"type":"string"},"language":{"type":"string","enum":["en","pt","es"]}},"required":["topic"]}},
 {"name":"calculate_citation_share","description":"Calculate Citation Share from cited URLs in a comparable answer set. Mentions without URL do not count.",
  "inputSchema":{"type":"object","properties":{"cited_urls":{"type":"array","items":{"type":"string"}},"target_domain":{"type":"string"}},"required":["cited_urls","target_domain"]}},
]

def call(name, args):
    if name == "audit_ai_visibility": return audit_site(args["url"])
    if name == "check_ai_crawler_access":
        u = args["url"] if "://" in args["url"] else "https://" + args["url"]
        p = urlparse(u); _, t = fetch_text(f"{p.scheme}://{p.hostname}/robots.txt"); return parse_robots(t)
    if name == "validate_llms_txt":
        u = args["url"] if "://" in args["url"] else "https://" + args["url"]
        p = urlparse(u); _, t = fetch_text(f"{p.scheme}://{p.hostname}/llms.txt"); return validate_llms(t)
    if name == "query_fan_out": return query_fan_out(args["topic"], args.get("brand",""), args.get("language","en"))
    if name == "calculate_citation_share": return citation_share(args["cited_urls"], args["target_domain"])
    raise ValueError(f"Unknown tool: {name}")

def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        return {"jsonrpc":"2.0","id":mid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},
                "serverInfo":{"name":"citation-share-mcp","version":"0.1.0"}}}
    if method == "ping": return {"jsonrpc":"2.0","id":mid,"result":{}}
    if method == "tools/list": return {"jsonrpc":"2.0","id":mid,"result":{"tools":TOOLS}}
    if method == "tools/call":
        p = msg.get("params", {})
        try:
            out = call(p["name"], p.get("arguments", {}))
            return {"jsonrpc":"2.0","id":mid,"result":{"content":[{"type":"text","text":json.dumps(out,ensure_ascii=False,indent=2)}]}}
        except Exception as e:
            return {"jsonrpc":"2.0","id":mid,"result":{"isError":True,"content":[{"type":"text","text":str(e)}]}}
    if mid is None: return None
    return {"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":f"Method not found: {method}"}}

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try: resp = handle(json.loads(line))
        except Exception as e: resp = {"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":str(e)}}
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n"); sys.stdout.flush()

if __name__ == "__main__": main()
