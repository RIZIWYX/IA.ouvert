#!/usr/bin/env bash
# Copie UN fichier de liste.txt dans la publication $TAG de ce dépôt.
# - Télécharge depuis la source officielle, à une version figée (commit Hugging Face).
# - Calcule l'empreinte SHA-256 pendant le téléchargement et la compare à celle publiée
#   par Hugging Face (champ lfs) quand elle existe.
# - Coupe les fichiers de plus de 1900 Mio en morceaux (GitHub refuse plus de 2 Gio par fichier),
#   envoyés au fur et à mesure : il ne faut jamais plus d'un morceau sur le disque.
# - Écrit info/<nom>.json (taille, empreinte, morceaux, adresse d'origine) pour modeles.json.
# Usage : bash outils/copier.sh <numéro de ligne utile de LISTE (liste.txt par défaut), à partir de 1>
# REV (facultatif) impose le commit Hugging Face.
set -euo pipefail
N="$1"
LISTE="${LISTE:-liste.txt}"
LIGNE=$(grep -v '^#' "$LISTE" | grep -v '^$' | sed -n "${N}p")
[ -n "$LIGNE" ] || { echo "Pas de ligne $N"; exit 1; }
IFS='|' read -r NOM DEPOT CHEMIN <<<"$LIGNE"
MORCEAU=$((1900 * 1024 * 1024))
mkdir -p info travail
cd travail

ATTENDUE=""
if [[ "$DEPOT" == https://* ]]; then
  URL="$DEPOT"
  TAILLE=$(curl -sfIL "$URL" | tr -d '\r' | awk 'tolower($1)=="content-length:"{t=$2} END{print t}')
else
  REV="${REV:-$(curl -sf "https://huggingface.co/api/models/$DEPOT" | python3 -c 'import json,sys;print(json.load(sys.stdin)["sha"])')}"
  DOSSIER=$(dirname "$CHEMIN"); [ "$DOSSIER" = "." ] && DOSSIER="" || DOSSIER="/$DOSSIER"
  read -r ATTENDUE TAILLE < <(curl -sf "https://huggingface.co/api/models/$DEPOT/tree/$REV$DOSSIER" | python3 -c '
import json,sys
chemin=sys.argv[1]
for e in json.load(sys.stdin):
    if e["path"]==chemin:
        l=e.get("lfs") or {}
        print(l.get("oid","-"), l.get("size", e.get("size")))
        break
else:
    sys.exit("introuvable : "+chemin)
' "$CHEMIN")
  [ "$ATTENDUE" = "-" ] && ATTENDUE=""
  URL="https://huggingface.co/$DEPOT/resolve/$REV/$CHEMIN"
fi
echo "$NOM : $TAILLE octets depuis $URL"

rm -f somme parties.txt
if [ "$TAILLE" -le "$MORCEAU" ]; then
  curl -fL --retry 8 --retry-all-errors -o "$NOM" "$URL"
  sha256sum "$NOM" | cut -d' ' -f1 > somme
  gh release upload "$TAG" "$NOM" --clobber
  echo "$NOM $(stat -c%s "$NOM")" > parties.txt
  rm -f "$NOM"
else
  export TAG
  curl -fL --retry 8 --retry-all-errors "$URL" \
    | tee >(sha256sum | cut -d' ' -f1 > somme) \
    | split -b "$MORCEAU" -d -a 2 --filter='cat > "$FILE" && gh release upload "$TAG" "$FILE" --clobber && echo "$FILE $(stat -c%s "$FILE")" >> parties.txt && rm -f "$FILE"' - "$NOM.part"
  for _ in $(seq 120); do [ -s somme ] && break; sleep 1; done
fi
OBTENUE=$(cat somme)
TOTAL=$(awk '{s+=$2} END{print s}' parties.txt)
[ "$TOTAL" = "$TAILLE" ] || { echo "Taille $TOTAL au lieu de $TAILLE"; exit 1; }
if [ -n "$ATTENDUE" ] && [ "$OBTENUE" != "$ATTENDUE" ]; then
  echo "Empreinte $OBTENUE au lieu de $ATTENDUE (publiée par Hugging Face)"; exit 1
fi
python3 - "$NOM" "$TAILLE" "$OBTENUE" "$URL" <<'PY' > "../info/$NOM.json"
import json,sys
nom,taille,sha,url=sys.argv[1:]
parties=[{"nom":l.split()[0],"taille":int(l.split()[1])} for l in open("parties.txt")]
print(json.dumps({"nom":nom,"taille":int(taille),"sha256":sha,"parties":parties,"secours":url},ensure_ascii=False))
PY
cat "../info/$NOM.json"
