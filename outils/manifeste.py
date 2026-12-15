"""Assemble info/*.json en modeles.json, le manifeste que l'installateur de Patrimoine embarque."""
import json, pathlib, sys
source = sys.argv[1]
ordre = [l.split("|")[0] for l in open("liste.txt", encoding="utf-8") if l.strip() and not l.startswith("#")]
infos = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in pathlib.Path("info").glob("*.json")}
manquants = [n for n in ordre if n not in infos]
if manquants:
    sys.exit("Manquent : " + ", ".join(manquants))
m = {"source": source, "fichiers": [infos[n] for n in ordre]}
pathlib.Path("modeles.json").write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(m, ensure_ascii=False, indent=2))
