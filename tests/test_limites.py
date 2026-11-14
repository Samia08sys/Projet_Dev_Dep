"""Tests aux limites du contrat d'entrée (TP4, étape B)."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

from api.main import app

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"
pytestmark = pytest.mark.skipif(not MODELE.exists(), reason="modèle non produit : python src/train.py")


@pytest.fixture(scope="module")
def client():
    """Portée « module » : l'API démarre une fois pour tout le fichier (hypothesis l'exige)."""
    with TestClient(app) as c:  # le « with » exécute le lifespan : le modèle est chargé
        yield c


def en_json(valeur: object) -> bytes:
    """Corps de requête JSON, sous forme d'octets : permet aussi d'envoyer un corps invalide."""
    return json.dumps(valeur).encode("utf-8")


# Étape B.1 : huit cas au moins, chacun avec son code attendu.
CAS = [
    pytest.param(en_json({"text": ""}), 422, id="texte-vide"),
    pytest.param(en_json({"text": "   "}), 422, id="espaces-seuls"),
    pytest.param(en_json({"text": "a"}), 200, id="un-caractere"),
    pytest.param(en_json({"text": "a" * 2000}), 200, id="2000-caracteres"),
    pytest.param(en_json({"text": "a" * 2001}), 422, id="2001-caracteres"),
    pytest.param(en_json({}), 422, id="champ-absent"),
    pytest.param(en_json({"text": 42}), 422, id="mauvais-type"),
    pytest.param(b"pas du json", 422, id="corps-invalide"),
]


@pytest.mark.parametrize("corps, code_attendu", CAS)
def test_frontieres_du_contrat(client, corps, code_attendu):
    reponse = client.post("/predict", content=corps, headers={"Content-Type": "application/json"})
    assert reponse.status_code == code_attendu
    
    # Étape B.2 : pour chaque 422, vérifiez la forme
    if code_attendu == 422:
        detail = reponse.json()["detail"]
        assert isinstance(detail, list), f"Le detail doit être une liste, pas : {type(detail)}"
        assert len(detail) > 0
        assert "loc" in detail[0]
        assert "msg" in detail[0]
        assert "type" in detail[0]


# Étape B.5 : deux tests de propriété avec hypothesis
@settings(deadline=None)
@given(texte=st.text(min_size=1, max_size=2000).filter(lambda t: t.strip()))
def test_texte_valide_aleatoire(client, texte):
    """Tout texte de 1 à 2000 caractères non vides (une fois strippés) doit passer."""
    reponse = client.post("/predict", json={"text": texte})
    assert reponse.status_code == 200
    data = reponse.json()
    assert data["label"] in ("POSITIVE", "NEGATIVE", "INDETERMINE")
    assert 0 <= data["score"] <= 1


# On génère un texte à partir d'une liste de caractères d'espacement connus.
BLANCS = [" ", "\t", "\n", "\r", "\f", "\v", "\u00a0"]
@settings(deadline=None)
@given(texte=st.lists(st.sampled_from(BLANCS), min_size=1, max_size=50).map("".join))
def test_texte_blancs_aleatoire(client, texte):
    """Tout texte fait uniquement de blancs doit recevoir un 422 sous forme standard."""
    reponse = client.post("/predict", json={"text": texte})
    assert reponse.status_code == 422
    detail = reponse.json()["detail"]
    assert isinstance(detail, list)
    assert len(detail) > 0