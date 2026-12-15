"""Liste tous les fichiers d'un dépôt Hugging Face à un commit figé, pour archiver.yml.

Usage : python3 outils/lister.py <dépôt ou auto> <motif pour auto> [taille maximale en Go]
Écrit archive.txt (nom|dépôt|chemin, une ligne par fichier) et affiche REV=…, DEPOT=…, N=… .
« auto » prend le dépôt deepseek-ai le plus récent dont le nom contient le motif.
"""
import json, sys, urllib.request

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)

depot, motif = sys.argv[1], sys.argv[2]
if depot == "auto":
    liste = get("https://huggingface.co/api/models?author=deepseek-ai&search=" + motif + "&sort=lastModified&direction=-1&limit=20")
    for m in liste:
        print("trouvé :", m["id"], m.get("lastModified", ""), file=sys.stderr)
    depot = liste[0]["id"]
info = get(f"https://huggingface.co/api/models/{depot}")
rev = info["sha"]
fichiers = get(f"https://huggingface.co/api/models/{depot}/tree/{rev}?recursive=true")
fichiers = [f for f in fichiers if f.get("type") == "file" and not f["path"].split("/")[-1].startswith(".")]
total = sum((f.get("lfs") or {}).get("size", f.get("size", 0)) for f in fichiers)
with open("archive.txt", "w", encoding="utf-8") as out:
    for f in fichiers:
        out.write(f["path"].replace("/", "__") + "|" + depot + "|" + f["path"] + "\n")
print(f"{depot} @ {rev} : {len(fichiers)} fichiers, {total/1e9:.1f} Go", file=sys.stderr)
maxi = float(sys.argv[3]) if len(sys.argv) > 3 else 0
if maxi and total / 1e9 > maxi:
    sys.exit(f"Trop gros : {total/1e9:.1f} Go pour une limite de {maxi:.0f} Go. Rien n'est copié.")
print(f"REV={rev}\nDEPOT={depot}\nN={len(fichiers)}\nTOTAL_GO={total/1e9:.1f}")
