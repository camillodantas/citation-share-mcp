import sys, unittest
sys.path.insert(0, "src")
from citation_share_mcp.core import citation_share, parse_robots, query_fan_out, validate_llms
from citation_share_mcp.server import handle

class Core(unittest.TestCase):
    def test_robots_specific_beats_wildcard(self):
        r = parse_robots("User-agent: *\nDisallow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\nSitemap: https://example.com/sitemap.xml\n")
        self.assertEqual(r["bots"]["OAI-SearchBot"]["access_to_root"], "allowed")
        self.assertEqual(r["bots"]["PerplexityBot"]["access_to_root"], "blocked")
        self.assertEqual(r["sitemaps"], ["https://example.com/sitemap.xml"])
    def test_llms(self):
        v = validate_llms("# Acme\n> What Acme does.\n## Docs\n- [Guide](https://example.com/guide)\n- [API](https://example.com/api)\n- [About](https://example.com/about)\n")
        self.assertTrue(v["valid_structure"]); self.assertEqual(v["checks"]["link_count"], 3)
    def test_fan_out_pt(self):
        self.assertEqual(len(query_fan_out("consultor GEO", "Camillo Dantas", "pt")["subqueries"]), 12)
    def test_citation_share_dedupes(self):
        c = citation_share(["https://example.com/a", "https://www.example.com/a", "https://other.com/b"], "example.com")
        self.assertEqual(c["citation_share_percent"], 50.0)
    def test_mcp_tools_list(self):
        names = [t["name"] for t in handle({"method":"tools/list","id":1})["result"]["tools"]]
        self.assertIn("audit_ai_visibility", names); self.assertEqual(len(names), 5)

if __name__ == "__main__": unittest.main()
