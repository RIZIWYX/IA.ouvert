# IA.ouvert

Modèles d'IA à poids ouverts, copiés et épinglés (version figée, empreinte SHA-256 vérifiée).

## Publication patrimoine-v1

Copies des modèles utilisés par FortunIA, l'assistant IA 100 % local de l'application Patrimoine.
Chaque fichier est téléchargé depuis sa source officielle à une version figée, et son empreinte
SHA-256 est vérifiée. Les gros fichiers sont coupés en morceaux (`.part00`, `.part01`…) que
l'installateur recolle ; `modeles.json` donne la taille et l'empreinte de chaque fichier.

| Fichier | Origine | Licence |
|---|---|---|
| Qwen3 1.7B, 14B (GGUF) | [Qwen](https://huggingface.co/Qwen) | Apache-2.0 |
| Qwen3 4B et 30B-A3B Instruct 2507 (GGUF) | [Qwen](https://huggingface.co/Qwen), quantifiés par [Unsloth](https://huggingface.co/unsloth) | Apache-2.0 |
| ggml-small-q5_1.bin (Whisper small), ggml-large-v3-turbo-q5_0.bin (Whisper large-v3 turbo) | [OpenAI Whisper](https://github.com/openai/whisper), converti par [whisper.cpp](https://huggingface.co/ggerganov/whisper.cpp) | MIT |
| Piper (programme) | [rhasspy/piper](https://github.com/rhasspy/piper) | MIT |
| Voix fr_FR-siwis-medium | [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices), jeu de données SIWIS | CC-BY-4.0 |

## Archives

Dépôts Hugging Face copiés en entier (workflow « Archiver un modèle »), chacun dans sa publication :
par exemple `deepseek-v4-flash`. Les gros fichiers sont coupés en morceaux `.partNN` ; pour les
recoller : `cat nom.part* > nom`, puis comparer `sha256sum nom` avec `manifeste.json`.
