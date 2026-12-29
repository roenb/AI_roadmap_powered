"""One self-contained HTML preview of the wizard, with no server: python engine/petition/build_demo.py out.html"""
import json
import sys
from pathlib import Path

from engine.petition import core

ST = Path(__file__).parents[1] / "static"
c = core.content()
data = {"enabled": True, "signing": True, "min_age": 16, "operator": "", "privacy_url": "", "contact_email": "", "ai": None, "ui": c["ui"], "categories": c["categories"], "roles": c["roles"],
        "concerns": c["concerns"], "letter": c["letter"], "max_concerns": core.MAX_CONCERNS, "max_note": core.MAX_NOTE, "send_from": 100, "role_for": c["role_for"], "start_points": c["start_points"], "segments": c["segments"], "solutions": core.solutions(), "countries": core.countries(),
        "oems": [{k: o[k] for k in ("id", "category", "brand", "country", "website", "platform")} | {"count": 0} for o in core.base_oems()]}
css = """:root{color-scheme:light dark;--deep:light-dark(#fff,#0E1C18);--page:light-dark(#EEF2EC,#0B1613);--ink:light-dark(#14211D,#E9F1EC);--ink2:light-dark(#4C5F57,#A9B8B0);--navy:#16332B;--card:light-dark(#fff,#12241F);
--card2:light-dark(#E3EBE4,#1B332C);--line:light-dark(#D5DED7,#27423A);--line-strong:light-dark(#8FA399,#4A675D);--teal:light-dark(#0B7A57,#34D399);--teal2:var(--teal);--red:light-dark(#B4232A,#FF8A8A)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--page);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:Archivo,Inter,sans-serif;margin:0;line-height:1.12}a{color:var(--teal)}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px clamp(16px,4vw,40px);background:#16332B}
.logo{color:#fff;text-decoration:none;font:800 17px/1 Archivo,sans-serif}.petition .p-lang button{color:#C9D8D0}.petition .p-lang button[aria-pressed=true]{color:#14211D;background:#EEF2EC}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:50px;padding:0 24px;border:0;border-radius:12px;background:#FBBF24;color:#14211D;font:700 16px/1 Inter,sans-serif;cursor:pointer}
.btn:disabled{opacity:.45;cursor:not-allowed}.btn-ghost{background:none;color:var(--ink);border:1px solid var(--line-strong)}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}"""
desc = ("A three-step petition asking companies for AI controls. A person picks one of about 390 companies behind routers, switches, servers, cars and hosting, adjusts what matters to them, can suggest existing solutions, "
        "and signs or copies the request in English or German. Includes a comparison table of fourteen solutions. Preview: nothing is saved. A light page with a dark green panel whose lights show the current step.")
html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI controls petition</title>
<meta name="claude:search" content="{desc}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800&family=Inter:wght@400;500;600;700&display=swap">
<style>{css}
{(ST / 'petition.css').read_text()}</style></head>
<body class="petition"><header class="top"><span class="logo">AI controls petition</span><div class="p-lang" role="group" aria-label="Language"><button type="button" data-lang="en">English</button><button type="button" data-lang="de">Deutsch</button></div></header>
<main id="p-app" tabindex="-1"></main><div id="p-live" class="p-sr" role="status" aria-live="polite"></div>
<script>window.PETITION_DEMO={json.dumps(data, ensure_ascii=False).replace('</', '<\\/')}</script>
<script>{(ST / 'petition.js').read_text()}</script></body></html>"""
Path(sys.argv[1]).write_text(html, encoding="utf-8")
print(sys.argv[1], len(html))
