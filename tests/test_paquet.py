"""Tests du paquet installé (TP4 - chapitre 5)."""
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

# On ignore ces tests si le paquet n'est pas installé (c'est-à-dire si on est dans le dépôt source)
# sauf si on les lance depuis le script de vérification (VERIFICATION_LIVRABLE=1)
_spec = importlib.util.find_spec("sentiment_app")
if not (_spec and "site-packages" in (_spec.origin or "")) and not os.environ.get("VERIFICATION_LIVRABLE"):
    pytest.skip("paquet non installé : python scripts/verifier_livrable.py", allow_module_level=True)

import sentiment_app  # noqa: E402

# La commande est installée à côté de l'interpréteur qui lance les tests
COMMANDE = shutil.which("sentiment", path=str(Path(sys.executable).parent))

def test_importe_depuis_le_paquet_installe():
    assert "site-packages" in sentiment_app.__file__, "le test lit les sources, pas la roue installée"

def test_predict_renvoie_label_et_score():
    from sentiment_app import predict
    r = predict("Livraison rapide, très satisfait")
    assert r["label"] in {"positive", "negative"}
    assert 0.0 <= r["score"] <= 1.0

def test_predict_texte_vide_leve_valueerror():
    from sentiment_app import predict
    with pytest.raises(ValueError):
        predict("   ")

def test_commande_installee():
    assert COMMANDE is not None, "la commande 'sentiment' n'est pas installée"
    r = subprocess.run([COMMANDE, "--json", "Très bon produit"], capture_output=True, text=True)
    assert r.returncode == 0
    assert '"label"' in r.stdout

def test_commande_version():
    r = subprocess.run([COMMANDE, "--version"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "1.0.0" in r.stdout

def test_commande_texte_vide():
    r = subprocess.run([COMMANDE, "   "], capture_output=True, text=True)
    assert r.returncode == 2
    assert "erreur" in r.stderr