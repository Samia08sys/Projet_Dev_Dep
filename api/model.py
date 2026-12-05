"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de src/predict.py, qui charge models/sentiment.joblib une seule fois.
"""
import logging
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from predict import charger_modele  # noqa: E402
from predict import predict as _predict  # noqa: E402

logger = logging.getLogger("uvicorn.error")

# Chemin par défaut, surchargeable par la variable d'environnement MODEL_PATH
MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/sentiment.joblib"))

SEUIL_ABSTENTION = 0.60


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else MODEL_PATH
        logger.info("Chargement du modèle depuis %s", self.path)
        charger_modele(self.path)  # échoue immédiatement si le joblib manque

    def predict(self, text: str) -> dict:
        """Renvoie {'label': 'POSITIVE'|'NEGATIVE'|'INDETERMINE', 'score': float, 'text': aperçu}."""
        r = _predict(text, path=self.path)  # ← passer self.path
        ...

        label = r["label"].upper()
        score = r["score"]

        # Logique d'abstention du TP4
        if score < SEUIL_ABSTENTION:
            label = "INDETERMINE"

        return {"label": label, "score": score, "text": text[:100]}


def load_model(path: Path | None = None) -> SentimentClassifier:
    """Construit le classifier en chargeant le modèle depuis le chemin donné."""
    return SentimentClassifier(path)