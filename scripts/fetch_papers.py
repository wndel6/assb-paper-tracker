#!/usr/bin/env python3
"""Daily ASSB literature harvesting from OpenAlex."""
import json, os, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path("data/papers.json")
MAILTO = os.getenv("OPENALEX_MAILTO", "")
TOPICS = {
 "all": '"all-solid-state battery" OR "solid-state battery"',
 "sulfide": '"sulfide solid electrolyte" OR "sulfide-based solid-state battery" OR LPSCl',
 "cathode": '("all-solid-state battery" OR "solid-state battery") AND (cathode OR "composite cathode")',
 "interface": '("all-solid-state battery" OR "solid-state battery") AND (interface OR interfacial OR impedance OR resistance)',
 "process": '("all-solid-state battery" OR "solid-state battery") AND (electrode OR slurry OR binder OR "carbon nanotube" OR CNT)',
 "anode": '("all-solid-state battery" OR "solid-state battery") AND (anode OR "lithium metal" OR silicon)',
}
def get_json(url):
    req=urllib.request.Request(url,headers={"User-Agent":"ASSB-Paper-Tracker/1.0"})
    with urllib.request.urlopen(req,timeout=45) as r:return json.loads(r.read().decode("utf-8"))
def abstract(inv):
    if not inv:return ""
    words=[]
    for word, positions in inv.items():
        for pos in positions:
            if pos < 20000:
                if len(words)<=pos: words.extend([""]*(pos+1-len(words)))
                words[pos]=word
    return " ".join(w for w in words if w)
def classify(title, abst):
    t=(title+" "+abst).lower()
    found=[]
    checks={
      "sulfide":["sulfide","lpscl","argyrodite","li6ps5cl","li2s-p2s5"],
      "cathode":["cathode","composite cathode","active material"],
      "interface":["interface","interfacial","impedance","resistance"],
      "process":["slurry","binder","electrode processing","carbon nanotube","cnt","coating"],
      "anode":["anode","lithium metal","silicon anode"],
    }
    for key, terms in checks.items():
        if any(x in t for x in terms):found.append(key)
    return found
def main():
    today=datetime.now(timezone.utc).date()
    since=(today-timedelta(days=1825)).isoformat()
    merged={}
    for key, query in TOPICS.items():
        params={"search":query,"filter":f"from_publication_date:{since},type:article|preprint",
                "sort":"publication_date:desc","per-page":"100",
                "select":"id,doi,title,publication_date,type,authorships,primary_location,open_access,abstract_inverted_index"}
        if MAILTO: params["mailto"]=MAILTO
        url="https://api.openalex.org/works?"+urllib.parse.urlencode(params)
        data=get_json(url)
        for w in data.get("results",[]):
            title=(w.get("title") or "").strip()
            if not title: continue
            abs_text=abstract(w.get("abstract_inverted_index"))
            loc=w.get("primary_location") or {}
            source=loc.get("source") or {}
            authors=[a.get("author",{}).get("display_name","") for a in (w.get("authorships") or [])[:5]]
            doi=w.get("doi")
            landing=loc.get("landing_page_url")
            url_out=doi or landing or w.get("id")
            entry={"id":w["id"],"title":title,"date":w.get("publication_date") or "",
                   "type":w.get("type") or "article","doi":doi,"url":url_out,
                   "journal":source.get("display_name") or "",
                   "authors":[a for a in authors if a],"abstract":abs_text,
                   "open_access":bool((w.get("open_access") or {}).get("is_oa")),
                   "categories":classify(title,abs_text)}
            entry["search_text"]=" ".join([title,entry["journal"]," ".join(entry["authors"]),abs_text])
            if key!="all" and key not in entry["categories"]: entry["categories"].append(key)
            merged[entry["id"]]=entry
        time.sleep(0.15)
        print(f"{key}: {len(data.get('results',[]))} works")
    papers=sorted(merged.values(),key=lambda x:x.get("date",""),reverse=True)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    payload={"updated_at":datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
             "source":"OpenAlex","count":len(papers),"papers":papers}
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Saved {len(papers)} unique papers to {OUT}")
if __name__=="__main__": main()
