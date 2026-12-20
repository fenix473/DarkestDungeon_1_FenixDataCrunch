"""Download the Darkest Dungeon wiki pages used by build.py.  Usage: python3 scripts/fetch_wiki.py raw_wikitext [extra titles...]"""
import json, sys, urllib.request, urllib.parse, os, time
A="https://darkestdungeon.wiki.gg/api.php"
OUT=sys.argv[1] if len(sys.argv) > 1 else "raw_wikitext"
os.makedirs(OUT, exist_ok=True)
def api(**p):
    p.update(format="json", formatversion="2")
    url=A+"?"+urllib.parse.urlencode(p)
    req=urllib.request.Request(url, headers={"User-Agent":"dd-data-collector/1.0"})
    for i in range(4):
        try: return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e: time.sleep(2*(i+1)); err=e
    raise err
titles=set()
for cat in ["Enemies","Bosses","Darkest Dungeon Enemies","Crimson Court Enemies","Color of Madness Enemies","Heroes","Locations","Champion Enemy","Crimson Court","The Butcher's Circus"]:
    cont={}
    while True:
        r=api(action="query",list="categorymembers",cmtitle="Category:"+cat,cmlimit=500,cmnamespace=0,**cont)
        for m in r["query"]["categorymembers"]: titles.add(m["title"])
        if "continue" in r: cont={"cmcontinue":r["continue"]["cmcontinue"]}
        else: break
for t in ["Template:EnemyInfobox"]:
    r=api(action="query",list="embeddedin",eititle=t,eilimit=500,einamespace=0)
    for m in r["query"]["embeddedin"]: titles.add(m["title"])
EXTRA = ["Ruins", "Weald", "Warrens", "Cove", "Courtyard", "Farmstead", "Darkest Dungeon (location)", "Enemies",
         "Enemies (Darkest Dungeon)", "Heroes", "Resolve Level", "Stun", "Bone Spearman", "Bone Captain", "Bone Bearer",
         "Ghoul", "Chevalier", "Courtesan", "Brigand Raider", "Brigand Hunter", "Crone", "Unclean Giant", "Hateful Virago",
         "Necrotic Fungus", "Large Carrion Eater", "Swinetaur", "Swine Skiver", "Uca Major", "Squiffy Ghast", "Webber",
         "Spitter", "Supplicant", "Carrion Eater", "Rabid Gnasher", "Shambler", "The Collector", "Wilbur"]
titles |= set(EXTRA) | set(sys.argv[2:])
titles=sorted(titles)
print(len(titles),"titles")
for i in range(0,len(titles),50):
    r=api(action="query",prop="revisions",rvprop="content",rvslots="main",titles="|".join(titles[i:i+50]),redirects=1)
    for p in r["query"]["pages"]:
        if "revisions" not in p: print("missing",p["title"]); continue
        c=p["revisions"][0]["slots"]["main"]["content"]
        open(os.path.join(OUT,p["title"].replace("/","_")+".wiki"),"w").write(c)

# curio data lives in a Lua data module, saved separately for scripts/build_curios.py
os.makedirs(os.path.join(OUT, "curios"), exist_ok=True)
r=api(action="query",prop="revisions",rvprop="content",rvslots="main",titles="Module:Curios/Data")
open(os.path.join(OUT, "curios", "Module_Curios_Data.lua"),"w").write(r["query"]["pages"][0]["revisions"][0]["slots"]["main"]["content"])
