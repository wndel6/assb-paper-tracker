#!/usr/bin/env python3
"""Daily, precision-first ASSB literature harvesting from OpenAlex."""
import json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path("data/papers.json")
MAILTO = os.getenv("OPENALEX_MAILTO", "")
# Broad retrieval queries; strict relevance screening is applied below.
TOPICS = {
    "all": '"all-solid-state battery" OR "solid-state battery"',
    "sulfide": '"sulfide solid electrolyte" OR "sulfide-based solid-state battery" OR LPSCl',
    "cathode": '("all-solid-state battery" OR "solid-state battery") AND (cathode OR "composite cathode")',
    "interface": '("all-solid-state battery" OR "solid-state battery") AND (interface OR interfacial OR impedance OR resistance)',
    "process": '("all-solid-state battery" OR "solid-state battery") AND (electrode OR slurry OR binder OR "carbon nanotube" OR CNT)',
    "anode": '("all-solid-state battery" OR "solid-state battery") AND (anode OR "lithium metal" OR silicon)',
}

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ASSB-Paper-Tracker/1.1"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode("utf-8"))

def abstract(inv):
    if not inv:
        return ""
    words = []
    for word, positions in inv.items():
        for pos in positions:
            if pos < 20000:
                if len(words) <= pos:
                    words.extend([""] * (pos + 1 - len(words)))
                words[pos] = word
    return " ".join(w for w in words if w)

def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()

def is_assb_relevant(title, abst):
    """Require explicit solid-state battery context, not just a solid electrolyte."""
    t = normalize(title + " " + abst)
    patterns = [
        r"all solid state batter(?:y|ies)",
        r"solid state batter(?:y|ies)",
        r"solid state lithium batter(?:y|ies)",
        r"assb",
    ]
    explicit = any(re.search(p, t) for p in patterns)
    # ASSB acronym alone is ambiguous; require battery/electrochemical context too.
    if re.search(r"\bassb\b", t) and not re.search(r"batter|lithium|electrochemical", t):
        return False
    return explicit

def classify(title, abst):
    t = normalize(title + " " + abst)
    checks = {
        "sulfide": [r"\bsulfide\b", r"\blpscl\b", r"argyrodite", r"li6ps5cl", r"li2s p2s5", r"thiophosphate"],
        "cathode": [r"\bcathode\b", r"composite cathode", r"cathode active material"],
        "interface": [r"\binterface\b", r"interfacial", r"impedance", r"\bresistance\b", r"contact loss"],
        "process": [r"\bslurry\b", r"\bbinder\b", r"electrode processing", r"carbon nanotube", r"\bcnt\b", r"\bcoating\b", r"calender"],
        "anode": [r"\banode\b", r"lithium metal", r"silicon anode", r"lithium deposition"],
    }
    matched = [key for key, patterns in checks.items()
               if any(re.search(p, t) for p in patterns)]
    # Treat sulfide-based ASSB as the primary scope. Other ASSB chemistries
    # (oxide, halide, polymer, etc.) are grouped only under "other".
    return matched if "sulfide" in matched else ["other"]

def main():
    today = datetime.now(timezone.utc).date()
    since = (today - timedelta(days=1825)).isoformat()
    until = today.isoformat()
    merged = {}
    rejected = 0
    for key, query in TOPICS.items():
        params = {
            "search": query,
            "filter": f"from_publication_date:{since},to_publication_date:{until},type:article|preprint",
            "sort": "publication_date:desc",
            "per-page": "100",
            "select": "id,doi,title,publication_date,type,authorships,primary_location,open_access,abstract_inverted_index",
        }
        if MAILTO:
            params["mailto"] = MAILTO
        data = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
        for w in data.get("results", []):
            title = (w.get("title") or "").strip()
            if not title:
                rejected += 1
                continue
            date = w.get("publication_date") or ""
            # Guard against malformed/future metadata even if the API filter misses it.
            if not date or date > until or date < since:
                rejected += 1
                continue
            abs_text = abstract(w.get("abstract_inverted_index"))
            if not is_assb_relevant(title, abs_text):
                rejected += 1
                continue
            loc = w.get("primary_location") or {}
            source = loc.get("source") or {}
            authors = [a.get("author", {}).get("display_name", "")
                       for a in (w.get("authorships") or [])[:5]]
            doi = w.get("doi")
            landing = loc.get("landing_page_url")
            categories = classify(title, abs_text)
            entry = {
                "id": w["id"], "title": title, "date": date,
                "type": w.get("type") or "article", "doi": doi,
                "url": doi or landing or w.get("id"),
                "journal": source.get("display_name") or "",
                "authors": [a for a in authors if a], "abstract": abs_text,
                "open_access": bool((w.get("open_access") or {}).get("is_oa")),
                "categories": categories,
                "relevance": "high" if re.search(r"all solid state batter|solid state batter", normalize(title)) else "screened",
            }
            entry["search_text"] = " ".join(
                [title, entry["journal"], " ".join(entry["authors"]), abs_text])
            merged[entry["id"]] = entry
        time.sleep(0.2)
        print(f"{key}: {len(data.get('results', []))} retrieved")
    papers = sorted(merged.values(), key=lambda x: x.get("date", ""), reverse=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "OpenAlex",
        "count": len(papers),
        "papers": papers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(papers)} screened papers; rejected {rejected} records.")
if __name__ == "__main__":
    main()
