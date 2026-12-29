"""Compile content/oems.src.txt -> content/oems.json.  python engine/petition/build_oems.py [--check]
--check asks every website over HTTPS and records only whether the domain answered and on which date. It never looks for,
guesses or stores contact addresses: an administrator enters and verifies the contact before anything can be delivered."""
import datetime
import json
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).parent / "content"


def slug(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def rows() -> list[dict]:
    out, seen = [], set()
    for ln in (D / "oems.src.txt").read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        cat, brand, cc, web, plat, planes = ln.split("|")
        i = slug(brand)
        if i in seen:
            raise SystemExit(f"duplicate: {i}")
        seen.add(i)
        out.append({"id": i, "category": cat, "brand": brand, "country": cc.replace("--", ""), "website": web, "platform": plat,
                    "planes": planes})
    return out


def answered(o: dict) -> bool:
    import subprocess
    for host in (o["website"], "www." + o["website"]):
        r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "15", "-L", "--max-redirs", "5", "-w", "%{http_code}", f"https://{host}/"],
                           capture_output=True, text=True)
        if r.stdout.strip()[-3:] not in ("", "000"):
            return True
    return False


if __name__ == "__main__":
    o = rows()
    if "--check" in sys.argv:
        with ThreadPoolExecutor(16) as ex:
            for x, ok in zip(o, ex.map(answered, o)):
                x["domain_checked"] = datetime.date.today().isoformat() if ok else ""
        print("no answer:", [x["brand"] + " " + x["website"] for x in o if not x["domain_checked"]])
    (D / "oems.json").write_text(json.dumps({"schema": "iaiso.petition.oems/1", "items": o}, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print(len(o), Counter(x["category"] for x in o))
