"""Vérificateur du livrable TP4 (paquet sentiment_app)."""
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DIST = RACINE / "dist"
ROUE = DIST / "sentiment_app-1.0.0-py3-none-any.whl"
SDIST = DIST / "sentiment_app-1.0.0.tar.gz"
RAPPORT = RACINE / "docs" / "livrable-tp4.txt"
AVIS = "Produit cassé et service injoignable, à fuir"

resultats = []

def noter(ok, message, detail=""):
    prefixe = "[OK]" if ok else "[ÉCHEC]"
    ligne = f"{prefixe} {message}"
    if detail:
        ligne += f" : {detail}"
    print(ligne)
    resultats.append((ok, ligne))
    return ok

def lancer(cmd, cwd):
    env = {**os.environ, "VERIFICATION_LIVRABLE": "1"}
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)

def terminer():
    conformes = all(ok for ok, _ in resultats)
    bilan = "CONFORME" if conformes else "NON CONFORME"
    print(f"\nBilan : {bilan}")
    
    RAPPORT.parent.mkdir(parents=True, exist_ok=True)
    RAPPORT.write_text("\n".join(ligne for _, ligne in resultats) + f"\n\nBilan : {bilan}\n", encoding="utf-8")
    print(f"Rapport : {RAPPORT.relative_to(RACINE)}")
    return 0 if conformes else 1

def main():
    print("Vérification du livrable TP4\n")
    
    # 1. Fichiers de dist/
    noter(ROUE.exists(), "roue présente", ROUE.name)
    noter(SDIST.exists(), "distribution source présente", SDIST.name)
    noter(len(list(DIST.glob("*"))) == 2 if DIST.exists() else False, "aucun autre fichier dans dist/")
    
    if not ROUE.exists():
        return terminer()

    # 2. Contenu de la roue
    import zipfile
    with zipfile.ZipFile(ROUE) as z:
        noms = z.namelist()
        noter("sentiment_app/modele/sentiment.joblib" in noms, "modèle embarqué dans la roue")
        noter("sentiment_app-1.0.0.dist-info/entry_points.txt" in noms, "commande « sentiment » déclarée")
        noter(not any("tests/" in n for n in noms), "pas de tests dans la roue")

    # 3. CHANGELOG
    changelog = RACINE / "CHANGELOG.md"
    noter(changelog.exists() and "[1.0.0]" in changelog.read_text(encoding="utf-8"), "CHANGELOG.md décrit cette version : [1.0.0]")

    # 4. Git tag (optionnel, on saute si pas de git)
    try:
        r = subprocess.run(["git", "describe", "--tags", "--exact-match"], cwd=RACINE, capture_output=True, text=True)
        if r.returncode == 0:
            noter(r.stdout.strip() == "v1.0.0", "étiquette Git sur le dernier commit", r.stdout.strip())
    except Exception:
        pass

    # 5. Installation et tests dans un environnement neuf
    with tempfile.TemporaryDirectory() as tmp:
        dossier = Path(tmp)
        venv.create(dossier / "env", with_pip=True)
        binaires = dossier / "env" / ("Scripts" if sys.platform == "win32" else "bin")
        python = binaires / ("python.exe" if sys.platform == "win32" else "python")
        
        r = lancer([str(python), "-m", "pip", "install", "-q", str(ROUE), "pytest"], dossier)
        if not noter(r.returncode == 0, "installation de la roue dans un environnement neuf", r.stderr.strip().splitlines()[-1] if r.returncode else ""):
            return terminer()
            
        r = lancer([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider", str(RACINE / "tests" / "test_paquet.py")], dossier)
        bilan = (r.stdout.strip().splitlines() or ["(aucune sortie)"])[-1]
        noter(r.returncode == 0 and "skipped" not in bilan, "tests lancés sur le paquet installé", bilan)
        
        commande = binaires / ("sentiment.exe" if sys.platform == "win32" else "sentiment")
        r = lancer([str(commande), "--json", AVIS], dossier)
        erreur = (r.stderr.strip().splitlines() or [""])[-1]
        noter(r.returncode == 0 and '"label"' in r.stdout, "commande installée", r.stdout.strip() or erreur)
        
    return terminer()

if __name__ == "__main__":
    sys.exit(main())