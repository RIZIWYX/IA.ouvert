"""Copie UN fichier de la liste (liste.txt, ou LISTE) dans la publication $TAG de ce dépôt.

- Télécharge depuis la source officielle, à une version figée (commit Hugging Face, ou REV).
- Les fichiers de plus de 1900 Mio sont coupés en morceaux : chaque morceau est téléchargé à
  part (en-tête Range, reprise en cas de coupure), envoyé, puis effacé. Il n'y a jamais plus
  d'un morceau sur le disque, et le téléchargement n'attend jamais l'envoi (le serveur coupait).
- L'empreinte SHA-256 du fichier entier est calculée au fil de l'eau et comparée à celle publiée
  par Hugging Face (champ lfs) quand elle existe.
- Écrit info/<nom>.json (taille, empreinte, morceaux, adresse d'origine) pour le manifeste.

Usage : python3 outils/copier.py <numéro de ligne utile, à partir de 1>
"""
import hashlib, json, os, subprocess, sys, time, urllib.request

MORCEAU = int(os.environ.get("MORCEAU_OCTETS", 1900 * 1024 * 1024))
TAG = os.environ["TAG"]
liste = os.environ.get("LISTE", "liste.txt")
lignes = [l.strip() for l in open(liste, encoding="utf-8") if l.strip() and not l.startswith("#")]
nom, depot, chemin = lignes[int(sys.argv[1]) - 1].split("|")


def get_json(url):
    for essai in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # réseau capricieux : on réessaie
            print("API :", e, file=sys.stderr)
            time.sleep(5 * (essai + 1))
    sys.exit("API injoignable : " + url)


attendue = ""
if depot.startswith("https://"):
    url = depot
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        taille = int(r.headers["Content-Length"])
else:
    rev = os.environ.get("REV") or get_json(f"https://huggingface.co/api/models/{depot}")["sha"]
    dossier = os.path.dirname(chemin)
    arbre = get_json(f"https://huggingface.co/api/models/{depot}/tree/{rev}" + (f"/{dossier}" if dossier else ""))
    e = next((x for x in arbre if x["path"] == chemin), None)
    if e is None:
        sys.exit("introuvable : " + chemin)
    lfs = e.get("lfs") or {}
    attendue = lfs.get("oid", "")
    taille = int(lfs.get("size", e.get("size", 0)))
    url = f"https://huggingface.co/{depot}/resolve/{rev}/{chemin}"
print(f"{nom} : {taille} octets depuis {url}", flush=True)


def telecharger(debut, fin, sortie, h):
    """Télécharge les octets [debut, fin) dans sortie en les ajoutant à l'empreinte h."""
    fait = 0
    essais = 0
    with open(sortie, "wb") as f:
        while debut + fait < fin:
            req = urllib.request.Request(url, headers={"Range": f"bytes={debut + fait}-{fin - 1}"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    if r.status != 206 and not (debut + fait == 0 and fin == taille):
                        raise IOError(f"reprise refusée (HTTP {r.status})")
                    while True:
                        b = r.read(8 << 20)
                        if not b:
                            break
                        b = b[: fin - debut - fait]
                        f.write(b)
                        h.update(b)
                        fait += len(b)
                        if debut + fait >= fin:
                            break
            except Exception as e:
                essais += 1
                print(f"coupure à {debut + fait} ({e}), essai {essais}", flush=True)
                if essais > 30:
                    raise
                time.sleep(min(60, 3 * essais))
    return fait


def envoyer(fichier):
    for essai in range(6):
        if subprocess.run(["gh", "release", "upload", TAG, fichier, "--clobber"]).returncode == 0:
            return
        time.sleep(20 * (essai + 1))
    sys.exit("envoi impossible : " + fichier)


os.makedirs("travail", exist_ok=True)
os.makedirs("info", exist_ok=True)
h = hashlib.sha256()
parties = []
if taille <= MORCEAU:
    bornes = [(nom, 0, taille)]
else:
    n = (taille + MORCEAU - 1) // MORCEAU
    bornes = [(f"{nom}.part{i:02d}", i * MORCEAU, min(taille, (i + 1) * MORCEAU)) for i in range(n)]
for nom_partie, debut, fin in bornes:
    p = os.path.join("travail", nom_partie)
    telecharger(debut, fin, p, h)
    assert os.path.getsize(p) == fin - debut, "morceau incomplet"
    envoyer(p)
    os.remove(p)
    parties.append({"nom": nom_partie, "taille": fin - debut})
    print(f"  {nom_partie} envoyé", flush=True)
obtenue = h.hexdigest()
if attendue and obtenue != attendue:
    sys.exit(f"Empreinte {obtenue} au lieu de {attendue} (publiée par Hugging Face)")
info = {"nom": nom, "taille": taille, "sha256": obtenue, "parties": parties, "secours": url}
with open(os.path.join("info", nom + ".json"), "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False)
print(json.dumps(info, ensure_ascii=False))
