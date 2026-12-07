"""
Regenerate the Abbreviations and Guide tabs from their single sources:
  tools/glossary.py -> docs/data/glossary.js + GLOSSARY.md   (standard library)
  MANUAL.md         -> docs/guide.html                       (needs: pip install mistune)

Usage: python tools/build_site_docs.py
"""
import html
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
from glossary import TERMS  # noqa: E402


def build_glossary():
    rows = [{"abbr": a, "full": f, "category": c, "note": n} for a, f, c, n in TERMS]
    (REPO / "docs" / "data").mkdir(parents=True, exist_ok=True)
    (REPO / "docs" / "data" / "glossary.js").write_text("window.GLOSSARY = " + json.dumps(rows) + ";\n")
    md = ["# Abbreviations", "", "Every short form used in this portfolio. Generated from `tools/glossary.py`.", ""]
    for cat in dict.fromkeys(r["category"] for r in rows):
        md += [f"## {cat}", "", "| Abbreviation | Full form | Meaning in this portfolio |", "|---|---|---|"]
        md += [f"| **{r['abbr']}** | {r['full']} | {r['note']} |" for r in rows if r["category"] == cat]
        md.append("")
    (REPO / "GLOSSARY.md").write_text("\n".join(md), encoding="utf-8")
    tbc = [r["abbr"] for r in rows if "TBC" in r["full"]]
    print(f"[docs] glossary: {len(rows)} terms" + (f" | still TBC: {', '.join(tbc)}" if tbc else ""))


def slug(text):
    t = re.sub(r"<[^>]+>", "", html.unescape(text)).strip().lower()
    t = re.sub(r"[^\w\s-]", "", t)
    return re.sub(r"\s+", "-", t)


def build_guide():
    try:
        import mistune
    except ImportError:
        print("[docs] mistune not installed: Guide tab NOT regenerated (pip install mistune)")
        return
    md = mistune.create_markdown(plugins=["table"])
    body = md((REPO / "MANUAL.md").read_text(encoding="utf-8"))
    body = re.sub(r"<h([23])>(.*?)</h\1>", lambda m: f'<h{m.group(1)} id="{slug(m.group(2))}">{m.group(2)}</h{m.group(1)}>', body)
    body = body.replace("<table>", '<table class="data">')
    page = TEMPLATE.replace("{{BODY}}", body)
    (REPO / "docs" / "guide.html").write_text(page, encoding="utf-8")
    print("[docs] guide.html regenerated from MANUAL.md")


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Guide | Farisi BI Portfolio</title>
<link rel="stylesheet" href="assets/style.css">
<style>
  .doc { max-width: 920px; margin: 24px auto 0; }
  .doc h1 { font-size: 26px; letter-spacing: -.015em; }
  .doc h2 { font-size: 19px; margin-top: 34px; padding-top: 18px; border-top: 1px solid var(--border); }
  .doc h3 { font-size: 15px; margin-top: 22px; }
  .doc p, .doc li { font-size: 14.5px; line-height: 1.65; }
  .doc pre { background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; overflow-x: auto; }
  .doc pre code { background: none; padding: 0; font-size: 12.5px; }
  .doc blockquote { border-left: 3px solid var(--accent); margin: 12px 0; padding: 4px 14px; background: var(--surface-2); border-radius: 0 8px 8px 0; }
  .doc table.data { margin: 8px 0 14px; }
  .doc table.data td { white-space: normal; }
  .doc hr { border: none; }
</style>
</head>
<body>
<header class="top"><div class="wrap">
  <div class="brand">Farisi Zain <small>BI Portfolio</small></div>
  <nav class="tabs" aria-label="Dashboards"></nav>
  <button id="theme" type="button" aria-label="Toggle dark mode">◐ Theme</button>
</div></header>
<main class="wrap"><article class="card doc">
{{BODY}}
</article>
<footer>Generated from <code>MANUAL.md</code> by <code>tools/build_site_docs.py</code>.</footer>
</main>
<script src="assets/charts.js"></script>
<script src="assets/nav.js"></script>
<script>Kit.initTheme();</script>
</body>
</html>
"""

if __name__ == "__main__":
    build_glossary()
    build_guide()
