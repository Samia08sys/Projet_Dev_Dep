#!/usr/bin/env python
"""Prédiction unitaire : la fonction que l'API de la semaine 3 appellera.

Usage :
  python src/predict.py "Livraison rapide, très satisfait"
  >>> from predict import predict ; predict("texte")
"""
import sys
from functools import lru_cache
from pathlib import Path

import joblib

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"


@lru_cache(maxsize=4)
def _charger_modele_par_chemin(chemin: str):
    """Charge un modèle une seule fois par chemin (cache LRU)."""
    fichier = Path(chemin)
    if not fichier.exists():
        raise FileNotFoundError(f"{fichier} absent : lancez python src/train.py")
    return joblib.load(fichier)


def charger_modele(path: Path | None = None):
    """Charge le modèle depuis `path` (ou MODELE par défaut). Cache par chemin."""
    chemin = Path(path) if path else MODELE
    return _charger_modele_par_chemin(str(chemin.resolve()))


def predict(texte: str, path: Path | None = None) -> dict:
    """Renvoie {'label': 'positive'|'negative', 'score': float}."""
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    pipeline = charger_modele(path)
    etiquette = pipeline.predict([texte])[0]
    score = float(pipeline.predict_proba([texte]).max())
    return {"label": etiquette, "score": round(score, 4)}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    resultat = predict(" ".join(sys.argv[1:]))
    print(f"{resultat['label']} (confiance {resultat['score']:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())