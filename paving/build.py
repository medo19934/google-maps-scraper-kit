"""Merge paving/parts/*.csv into the final lead list. Prints counts only, never scraped values.
Filters: website + phone, 5-200 reviews, relevant category, no supply stores / DOT /
government / rental / national chains (same name or website domain in 4+ states)."""
import csv, glob, os, re
from collections import Counter, defaultdict
from urllib.parse import urlparse

OUT = "paving-contractors-usa.csv"
EXCL_NAME = re.compile(r"sealmaster|gem ?seal|asphalt kingdom|home depot|lowe'?s|vulcan|martin marietta|"
                       r"oldcastle|granite construction|sherwin|ace hardware|tractor supply|united rentals|"
                       r"sunbelt rentals|herc rentals|department of transportation|\bdot\b|\bsuppl(y|ies)\b|"
                       r"\bmaterials?\b|\brentals?\b|\bwholesale|county|city of|state of|\bplant\b", re.I)
EXCL_CAT = re.compile(r"supplier|store|shop|wholesaler|manufacturer|dealer|rental|plant|government|"
                      r"transportation department|city hall|school|association|university", re.I)
RELEVANT = re.compile(r"asphalt|pav|strip|seal|parking lot|line mark|road|contractor|concrete|"
                      r"construction|excavat|driveway|traffic|pressure wash|snow", re.I)
ADDR = re.compile(r",\s*([^,]+?),\s*([A-Z]{2})\s+\d{5}")

def domain(u):
    try:
        d = urlparse(u if "://" in u else "http://" + u).netloc.lower()
    except ValueError:
        return ""
    return d[4:] if d.startswith("www.") else d

def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())

rows, seen = [], set()
drop = Counter()
for fn in sorted([p for p in glob.glob("paving/parts/*.csv") if not p.endswith(".tmp.csv")]):
    fstate = os.path.basename(fn).rsplit("_", 1)[1][:2]
    with open(fn, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            key = r.get("place_id") or norm(r.get("title")) + re.sub(r"\D", "", r.get("phone") or "")
            if key in seen:
                drop["duplicate"] += 1; continue
            seen.add(key)
            name, web, phone = (r.get(k, "").strip() for k in ("title", "website", "phone"))
            cat = r.get("category", "")
            cats = cat + " " + r.get("categories", "")
            try:
                rc = int(str(r.get("review_count", "")).replace(",", "") or -1)
            except ValueError:
                rc = -1
            if not web: drop["no website"] += 1; continue
            if not phone: drop["no phone"] += 1; continue
            if not 5 <= rc <= 200: drop["reviews outside 5-200"] += 1; continue
            if EXCL_NAME.search(name) or EXCL_CAT.search(cat): drop["supply/DOT/gov/rental"] += 1; continue
            if cat.lower().startswith("parking") and not re.search(r"contract|strip|mainten|pav", cat, re.I):
                drop["a parking lot, not a contractor"] += 1; continue
            if not RELEVANT.search(cats): drop["unrelated category"] += 1; continue
            m = ADDR.findall(r.get("address", ""))
            city, st = (m[-1][0].split(",")[-1].strip(), m[-1][1]) if m else ("", fstate)
            rows.append({"Company Name": name, "Owner/Decision Maker Name": "", "Phone": phone,
                         "Email": r.get("emails", ""), "Website": web, "City": city, "State": st,
                         "Google Reviews Count": rc, "_n": norm(name), "_d": domain(web)})

# National chains: same name or same website domain in 4+ states.
states_by = defaultdict(set)
for r in rows:
    states_by["n" + r["_n"]].add(r["State"]); states_by["d" + r["_d"]].add(r["State"])
final = []
for r in rows:
    if (r["_n"] and len(states_by["n" + r["_n"]]) >= 4) or (r["_d"] and len(states_by["d" + r["_d"]]) >= 4):
        drop["national chain (4+ states)"] += 1; continue
    final.append(r)

pri = {s: i for i, s in enumerate(["TX", "FL", "CA", "AZ", "GA", "NC", "SC", "TN"])}
final.sort(key=lambda r: (pri.get(r["State"], 99), r["State"], r["City"]))
cols = ["Company Name", "Owner/Decision Maker Name", "Phone", "Email", "Website", "City", "State", "Google Reviews Count"]
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader(); w.writerows(final)

st = Counter(r["State"] for r in final)
print(f"city files: {len(glob.glob('paving/parts/*.csv'))}  |  FINAL LEADS: {len(final)}")
print(f"with email: {sum(1 for r in final if r['Email'])}  |  states covered: {len(st)}")
print("priority states:", ", ".join(f"{s} {st[s]}" for s in pri))
print("dropped:", dict(drop))
print("saved:", os.path.abspath(OUT))
