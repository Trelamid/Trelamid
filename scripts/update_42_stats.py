import os
import json
import urllib.request
import urllib.parse
from pathlib import Path
from xml.sax.saxutils import escape

BASE = "https://api.intra.42.fr"
data = urllib.parse.urlencode({
    "grant_type": "client_credentials",
    "client_id": os.environ["FORTYTWO_UID"],
    "client_secret": os.environ["FORTYTWO_SECRET"],
}).encode()
with urllib.request.urlopen(urllib.request.Request(BASE + "/oauth/token", data=data), timeout=30) as response:
    token = json.load(response)["access_token"]

def get(path):
    request = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response), response.headers

user, _ = get("/v2/users/kdakota")
cursus = next(c for c in user["cursus_users"] if c["cursus"]["slug"] == "42")
level = float(cursus["level"])
campus = next((c for c in user["campus"] if c["id"] == next((x["campus_id"] for x in user.get("campus_users", []) if x.get("is_primary")), None)), user["campus"][0])
projects = []
page = 1
while True:
    batch, headers = get(f"/v2/users/{user['id']}/projects_users?page[size]=100&page[number]={page}")
    projects.extend(batch)
    if len(batch) < 100:
        break
    page += 1
done = {p["project"]["id"]: p for p in projects if cursus["cursus_id"] in p.get("cursus_ids", []) and p.get("validated?") is True}
marks = [p["final_mark"] for p in done.values() if p.get("final_mark") is not None]
average = f"{sum(marks)/len(marks):.1f}/100" if marks else "—"
name = escape(user["login"])
city = escape(campus["name"])
grade = escape(cursus.get("grade") or "Common Core")
progress = int((level % 1) * 100)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="460" height="198" viewBox="0 0 460 198" role="img" aria-label="42 Intra statistics">
<rect x="1" y="1" width="458" height="196" rx="10" fill="#101820" stroke="#364450"/>
<g font-family="Verdana,Arial,sans-serif" fill="#e5edf5">
<text x="22" y="31" font-size="21" font-weight="bold" fill="#00babc">42</text>
<text x="65" y="31" font-size="18" font-weight="bold">{name}</text>
<text x="22" y="56" font-size="12" fill="#9eacb9">{city} · {grade}</text>
<text x="22" y="86" font-size="15">Level {level:.2f}</text>
<rect x="22" y="98" width="416" height="9" rx="4" fill="#293944"/>
<rect x="22" y="98" width="{416 * progress / 100:.1f}" height="9" rx="4" fill="#00babc"/>
<text x="22" y="132" font-size="11" fill="#9eacb9">VALIDATED PROJECTS</text>
<text x="254" y="132" font-size="11" fill="#9eacb9">AVERAGE SCORE</text>
<text x="22" y="158" font-size="22" font-weight="bold">{len(done)}</text>
<text x="254" y="158" font-size="22" font-weight="bold">{average}</text>
<text x="22" y="181" font-size="10" fill="#9eacb9">42 Intra · Automatically updated</text>
</g></svg>'''
path = Path("assets/42-stats.svg")
path.parent.mkdir(exist_ok=True)
path.write_text(svg, encoding="utf-8")
