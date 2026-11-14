"""Tests d'intégration de l'API (TP4, étape D)."""
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import api.main
import api.model

def test_demarrage_reel_charge_le_modele():
    """L'API démarre réellement et le modèle est chargé."""
    with TestClient(api.main.app) as c:
        reponse = c.get("/health")
        assert reponse.status_code == 200
        assert reponse.json()["status"] == "OK"

def test_modele_absent_au_demarrage(monkeypatch):
    """Si le modèle est absent, l'API lève une erreur au démarrage."""
    # On force la fonction load_model à lever une erreur, simulant un fichier manquant
    def mock_load_model():
        raise FileNotFoundError("Modèle introuvable pour le test")
    
    # On remplace la fonction dans api.main (qui l'a importée)
    monkeypatch.setattr("api.main.load_model", mock_load_model)
    
    # L'API doit refuser de démarrer
    with pytest.raises(FileNotFoundError):
        with TestClient(api.main.app) as c:
            c.get("/health")


def test_modele_retire_de_l_app_state():
    """Si le modèle est retiré de l'état de l'application, l'API répond 503."""
    with TestClient(api.main.app) as c:
        # On sauvegarde l'état actuel
        modele_sauve = getattr(api.main.app.state, "classifier", None)
        # On retire le modèle
        if hasattr(api.main.app.state, "classifier"):
            del api.main.app.state.classifier
        
        reponse = c.post("/predict", json={"text": "test"})
        assert reponse.status_code == 503
        
        # On le remet pour ne pas casser les autres tests
        if modele_sauve:
            api.main.app.state.classifier = modele_sauve


def test_modele_en_panne_runtime_error(monkeypatch):
    """Si le modèle plante avec une RuntimeError, l'API répond 500."""
    with TestClient(api.main.app) as c:
        # On remplace la vraie méthode predict par une fonction qui plante
        def mock_predict(*args, **kwargs):
            raise RuntimeError("Le modèle a explosé")
            
        monkeypatch.setattr(api.main.app.state.classifier, "predict", mock_predict)

        reponse = c.post("/predict", json={"text": "test"})
        assert reponse.status_code == 500


def test_modele_en_panne_value_error(monkeypatch):
    """Si le modèle plante avec une ValueError (bug interne), l'API répond 500 et non 422."""
    with TestClient(api.main.app) as c:
        def mock_predict(*args, **kwargs):
            raise ValueError("bug interne")
            
        monkeypatch.setattr(api.main.app.state.classifier, "predict", mock_predict)

        reponse = c.post("/predict", json={"text": "test"})
        # C'est LE défaut à trouver : on ne doit pas avoir 422, mais 500
        assert reponse.status_code == 500