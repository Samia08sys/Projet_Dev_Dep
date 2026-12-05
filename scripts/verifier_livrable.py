"""Vérifie le livrable du TP4 (roue, tests, commande installée)."""
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DIST = RACINE / "dist"
RAPPORT = RACINE / "docs" / "livrable-tp4.txt"
AVIS = "Livraison rapide, produit conforme, très satisfait"

RESULTATS = []


def noter(ok: bool, titre: str, detail: str = "") -> bool:
    statut = "[OK]  " if ok else "[ÉCHEC]"
    ligne = f"{statut} {titre}"
    if detail:
        ligne += f" : {detail}"
    print(ligne)
    RESULTATS.append((ok, titre, detail))
    return ok


def lancer(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "VERIFICATION_LIVRABLE": "1"}
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=False)


def terminer() -> int:
    lignes = []
    for ok, titre, detail in RESULTATS:
        statut = "[OK]  " if ok else "[ÉCHEC]"
        lignes.append(f"{statut} {titre}" + (f" : {detail}" if detail else ""))
    conforme = all(ok for ok, _, _ in RESULTATS)
    bilan = "CONFORME" if conforme else "NON CONFORME"
    lignes.append(f"\nBilan : {bilan}")
    RAPPORT.parent.mkdir(parents=True, exist_ok=True)
    RAPPORT.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"\nBilan : {bilan}")
    print(f"Rapport : {RAPPORT}")
    return 0 if conforme else 1


def main() -> int:
    # 1. Vérifier la roue
    if not DIST.exists():
        return 0 if noter(False, "dossier dist/ présent") else 1
    roues = list(DIST.glob("*.whl"))
    if not noter(bool(roues), "roue présente", str(roues[0].name) if roues else "aucune"):
        return terminer()
    roue = roues[0]

    archives = list(DIST.glob("*.tar.gz"))
    noter(bool(archives), "distribution source présente",
          str(archives[0].name) if archives else "aucune")

    # 2. Vérifier le contenu de la roue
    import zipfile
    with zipfile.ZipFile(roue) as z:
        noms = z.namelist()
    noter(any("modele/sentiment.joblib" in n for n in noms),
          "modèle embarqué dans la roue")
    noter(any("entry_points.txt" in n for n in noms),
          "commande « sentiment » déclarée")
    noter(not any(n.startswith("test") for n in noms), "pas de tests dans la roue")

    # 3. Vérifier CHANGELOG et étiquette
    changelog = RACINE / "CHANGELOG.md"
    if changelog.exists():
        noter("[1.0.0]" in changelog.read_text(encoding="utf-8"),
              "CHANGELOG.md décrit cette version : [1.0.0]")
    else:
        noter(False, "CHANGELOG.md présent")

    r = subprocess.run(["git", "describe", "--tags", "--exact-match"],
                       cwd=RACINE, capture_output=True, text=True, check=False)
    noter(r.returncode == 0 and "v1.0.0" in r.stdout,
          "étiquette Git sur le dernier commit : v1.0.0")

    # 4. Installation dans un environnement neuf
    with tempfile.TemporaryDirectory() as tmp:
        dossier = Path(tmp)
        venv.create(dossier / "env", with_pip=True)
        binaires = dossier / "env" / ("Scripts" if sys.platform == "win32" else "bin")
        python = binaires / ("python.exe" if sys.platform == "win32" else "python")
        r = lancer([str(python), "-m", "pip", "install", "-q", str(roue), "pytest"], dossier)
        if not noter(r.returncode == 0, "installation de la roue dans un environnement neuf",
                     (r.stderr.strip().splitlines() or [""])[-1] if r.returncode else ""):
            return terminer()
        r = lancer([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider",
                    str(RACINE / "tests" / "test_paquet.py")], dossier)
        bilan = (r.stdout.strip().splitlines() or ["(aucune sortie)"])[-1]
        noter(r.returncode == 0 and "skipped" not in bilan,
              "tests lancés sur le paquet installé", bilan)

        commande = binaires / ("sentiment.exe" if sys.platform == "win32" else "sentiment")
        r = lancer([str(commande), "--json", AVIS], dossier)
        erreur = (r.stderr.strip().splitlines() or [""])[-1]
        noter(r.returncode == 0 and '"label"' in r.stdout,
              "commande installée", r.stdout.strip() or erreur)

    return terminer()


if __name__ == "__main__":
    raise SystemExit(main())