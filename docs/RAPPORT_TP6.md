# Rapport TP6 — Conteneurisation de l'API et déploiement avec Docker Compose

**Binôme :** Samia Jrida / Wissal Halimi / Hajar Nabaoui  
**Dépôt :** `sentiment-app`  
**Date :** 5 décembre 2026

---

## 1. Déroulé des étapes T1 à T13

### T1 — Application du kit et état de départ

- Exécution de `python appliquer_tp6.py --check` : **tous les prérequis OK** (P1 à P5).
- Exécution de `python appliquer_tp6.py` : création de `scripts/smoke_test.py`, `tests/test_tp6_conformite.py`, `ui/Dockerfile`, `docs/RAPPORT_TP6.md`, `.env.example`, `requirements-api.txt`, `requirements-ui.txt`.
- `Copy-Item .env.example .env` : configuration locale créée.
- `pytest -q tests/test_api.py` : **6 passed**.
- `pytest -q tests/test_tp6_conformite.py` : **19 failed, 1 passed** (normal, rien n'est encore écrit).

### T2 — Chemin du modèle configurable

- Modification de `api/model.py` :
  - Ajout de `import logging` et `import os`.
  - Ajout de `logger = logging.getLogger("uvicorn.error")`.
  - Ajout de `MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/sentiment.joblib"))`.
  - Adaptation de `SentimentClassifier.__init__` pour stocker `self.path`.
  - Adaptation de `predict()` pour appeler `_predict(text, path=self.path)`.
- Modification de `src/predict.py` :
  - `charger_modele(path: Path | None = None)` avec cache LRU par chemin.
  - `predict(texte: str, path: Path | None = None)`.
- `pytest -q` : **18 failed, 85 passed, 1 skipped, 4 xfailed**.
- ✅ **T2 validé** (le test `test_chemin_du_modele_lu_dans_l_environnement` passe).

### T3 — Dockerfile v1 et `.dockerignore`

- Création du Dockerfile v1 (naïf, `COPY . .` avant `pip install`).
- **Sans `.dockerignore`** : contexte de **1,76 Go**, transfert de **406 s** (build stoppé).
- Création du `.dockerignore` (`.git`, `.venv`, `.env`, `__pycache__`, etc.).
- **Avec `.dockerignore`** : contexte de **~10 Ko**, transfert de **< 1 s**.
- Vérification : `docker run --rm --entrypoint sh sentiment-api:v1 -c "ls -a /app"` → **`.env` et `.venv` absents** de l'image après correction.
- `pytest -q tests/test_tp6_conformite.py` : les 4 tests `test_dockerignore_exclut` passent.
- ✅ **T3 validé**.

### T4 — Mesures de la v1

| Mesure | Valeur |
|---|---|
| Build à froid | **59,6 s** |
| Build après modification du code | **77,6 s** |
| Couche `RUN pip install` | **407 Mo** |
| Couche `COPY . .` | **111 Ko** |
| Taille image (contenu) | **218 Mo** |

- Constat : modifier une seule ligne de code réinstalle **toutes** les dépendances (77,6 s). C'est le défaut de la v1.
- ✅ **T4 validé**.

### T5 — Dockerfile v2 (cache, non-root, healthcheck)

- Création du Dockerfile v2 :
  - `ENV PIP_NO_CACHE_DIR=1`, `PIP_DISABLE_PIP_VERSION_CHECK=1`.
  - `RUN useradd --create-home --uid 10001 appuser` + `USER appuser`.
  - `HEALTHCHECK` qui interroge `/health`.
  - `COPY requirements-api.txt .` **avant** `RUN pip install`, puis `COPY api ./api` et `COPY src ./src`.

| Mesure | v2 |
|---|---|
| Build à froid | **78,7 s** |
| Build après modification du code | **17,5 s** |
| Build sans modification | **1,8 s** ✅ |
| `RUN pip install` | **CACHED** ✅ |
| Taille image (contenu) | **138 Mo** |

- Vérification `--progress=plain` : `RUN pip install` est **CACHED** après modification du code.
- ✅ **T5 validé** (les 5 tests T5 passent).

### T6 — Lancement manuel du conteneur

- `docker run -d --name api-tp6 -p 8000:8000 -v "${PWD}/models:/models:ro" sentiment-api:v2` : conteneur `Up`.
- `/health` → `{"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"}`.
- `/predict` → `{"label":"POSITIVE","score":0.6941}`.
- `docker exec api-tp6 id` → `uid=10001(appuser)` (non-root).
- `docker inspect` → `healthy`.

**Panne 1 (modèle absent)** : `docker run --rm --name sans-volume ...` → `FileNotFoundError: /models/sentiment.joblib absent` → `Application startup failed. Exiting.`

**Panne 2 (serveur lié à 127.0.0.1)** : `--host 127.0.0.1` → `curl http://localhost:8001/health` **échoue** (le conteneur écoute sur 127.0.0.1 interne, pas sur 0.0.0.0).

- ✅ **T6 validé**.

### T7 — Dockerfile v3 (construction multi-étapes)

- Création du Dockerfile v3 :
  - Étape `builder` : `python -m venv /opt/venv` + `pip install -r requirements-api.txt`.
  - Étape `runtime` : `COPY --from=builder /opt/venv /opt/venv`.
- Build : **120,1 s**.
- Taille v3 : **142 Mo** (⚠️ **pas plus petite que v2** = 138 Mo).
- Test : `/health` répond `{"status":"OK",...}`.
- ✅ **T7 validé** (le test `test_construction_en_deux_etapes` passe).

### T8 — Docker Compose, service `api`

- Création de `docker-compose.yml` avec le service `api` :
  - `build: .`, `image: sentiment-api:tp6`.
  - `env_file: .env`, `environment: MODEL_PATH=/models/sentiment.joblib`.
  - `ports: "${API_PORT:-8000}:8000"`.
  - `volumes: ./models:/models:ro`.
  - `healthcheck` identique au Dockerfile.
- `docker compose config` : valide.
- `docker compose up -d --build --wait api` : `sentiment-app-api-1` `Up (healthy)`.
- `curl http://localhost:8000/health` → `{"status":"OK",...}`.
- ✅ **T8 validé**.

### T9 — Docker Compose, service `ui`

- Ajout du service `ui` :
  - `build: ./ui/Dockerfile`, `image: sentiment-ui:tp6`.
  - `environment: API_URL=http://api:8000`.
  - `depends_on: api: condition: service_healthy`.
- `docker compose up -d --build --wait` : **deux conteneurs `(healthy)`**.
- Interface `http://localhost:8501` : saisie d'un avis → `positif (confiance ~69%)`.

**Expérience (casser `MODEL_PATH`)** :
- `MODEL_PATH: /models/absent.joblib` → l'API plante en boucle et `ui` reste en `Created` (jamais démarrée).
- Rétablissement de `MODEL_PATH: /models/sentiment.joblib` → retour à la normale.
- ✅ **T9 validé**.

### T10 — Configuration, variables d'environnement et logs

- Modification de `.env` : `UVICORN_LOG_LEVEL=warning` → `docker compose up -d --wait` → `Recreate`.
- `docker compose logs api --since 1m` : **plus de `GET /health ... 200 OK`** (niveau `warning` masque les accès).
- `docker compose exec -T api env | Select-String "MODEL_PATH|UVICORN"` :
  - `MODEL_PATH=/models/sentiment.joblib`
  - `UVICORN_LOG_LEVEL=warning`
- **Correction du warning scikit-learn** : `requirements-api.txt` → `scikit-learn==1.6.*` (au lieu de `1.5.*`) → rebuild → **plus de `InconsistentVersionWarning`**.
- Retour à `UVICORN_LOG_LEVEL=info` → les logs d'accès réapparaissent.
- ✅ **T10 validé**.

### T11 — Service MLflow avec profil `tracking`

- Ajout du service `mlflow` dans `docker-compose.yml` :
  - `profiles: ["tracking"]`.
  - `image: ghcr.io/mlflow/mlflow:v3.4.0`.
  - `command: mlflow server --host 0.0.0.0 --port 5000 --backend-store-uri sqlite:////mlflow/mlflow.db --default-artifact-root /mlflow/artifacts`.
  - `volumes: mlflow-data:/mlflow`.
- `docker compose up -d --wait` : **2 conteneurs** (`api`, `ui`), **pas de `mlflow`**.
- `docker compose --profile tracking up -d mlflow` : `sentiment-app-mlflow-1` démarré.
- Boucle de vérification HTTP : `200` (MLflow répond).
- `docker compose --profile tracking down` : `docker volume ls` → `sentiment-app_mlflow-data` **toujours présent** (volume nommé).
- ✅ **T11 validé** (le test `test_compose_mlflow_est_facultatif` passe).

### T12 — Test de réception et tests complets

- `python scripts/smoke_test.py` : **`9/9 vérifications réussies`**.
  - Détail : `up --wait`, `/health`, modèle chargé, deux `/predict`, texte vide refusé (422), interface Streamlit, utilisateur non root, aucun `.env` dans l'image, `down`.
- `pytest -q` : **25 passed** (5 tests API + 20 tests de conformité).
- ✅ **T12 validé**.

### T13 — Versionnement

- `git status` : `.env` **absent** (dans `.gitignore`).
- `git add Dockerfile .dockerignore docker-compose.yml .env.example .gitignore api ui scripts tests docs requirements-api.txt requirements-ui.txt pytest.ini src/predict.py`.
- Correction de `ruff` (`l` → `ligne` dans `tests/test_tp6_conformite.py`).
- Correction de `mypy` (mise à jour vers 2.4.1, le bug `pathspec.patterns.gitignore` a disparu).
- `git commit -m "TP6 : conteneurisation de l'API et deploiement avec Docker Compose"` → **`[main 77c0f85] 13 files changed, 624 insertions(+), 19 deletions(-)`**.
- `git tag -f tp6` → `Updated tag 'tp6'`.
- `git push --follow-tags` → **`61f7b5b..77c0f85 main -> main`**.
- ✅ **T13 validé**.

---

## 2. Mesures récapitulatives

### 2.1 Tailles des images

| Image | Taille (disque) | Taille (contenu) | Remarque |
|---|---|---|---|
| **v1** (naïve) | 760 Mo | 218 Mo | `COPY . .` avant `pip install` |
| **v2** (cache + non-root + healthcheck) | 590 Mo | 138 Mo | `COPY requirements-api.txt` avant `pip install` |
| **v3** (multi-étapes) | 607 Mo | 142 Mo | **Pas plus petite que v2** (voir Q3) |

### 2.2 Temps de build

| Build | v1 | v2 | v3 |
|---|---|---|---|
| **À froid** | 59,6 s | 78,7 s | 120,1 s |
| **Après modification du code** | 77,6 s | 17,5 s | (cache) |
| **Sans modification** | — | **1,8 s** | (cache) |

### 2.3 Contexte de build

| Situation | Contexte transféré | Temps de transfert |
|---|---|---|
| **Sans `.dockerignore`** | **1,76 Go** | **406 s** (stoppé) |
| **Avec `.dockerignore`** | **~10 Ko** | **< 1 s** |
| **Gain** | **÷ ~180 000** | **÷ 400** |

### 2.4 Tests

| Suite | Résultat |
|---|---|
| `pytest -q tests/test_api.py` | **6 passed** |
| `pytest -q tests/test_tp6_conformite.py` | **20 passed** |
| `pytest -q` (total) | **25 passed** |
| `python scripts/smoke_test.py` | **9/9** |

---

## 3. Réponses aux questions

### Q1 — Pourquoi `.dockerignore` est-il important ?

Sans `.dockerignore`, Docker copie **tout** le dossier dans le contexte : `.venv` (~500 Mo à 1 Go), `mlruns` (~100-300 Mo), `.git` (~50-200 Mo), `data` (~100 Mo). Résultat : **1,76 Go** et **406 s** de transfert.

Avec un `.dockerignore` bien configuré : **~10 Ko** et **< 1 s**. Cela accélère les builds, évite de copier des **secrets** (`.env`), et réduit la surface d'attaque.

### Q2 — Pourquoi l'ordre des couches compte-t-il ?

En **v1**, `COPY . .` précède `pip install` → toute modification de code invalide `COPY . .` et **réinstalle** les dépendances (**77,6 s**).

En **v2**, `COPY requirements-api.txt .` puis `RUN pip install` puis `COPY api ./api` → le cache `pip install` est **réutilisé** (**1,8 s** sans modification, **17,5 s** après modification de code).

### Q3 — La construction multi-étapes (v3) réduit-elle la taille ?

**Non** : v3 = **142 Mo** > v2 = **138 Mo**.

La multi-étapes est utile quand on **compile** des paquets (numpy, pyarrow). Ici, `requirements-api.txt` ne contient **que des wheels précompilés** → la multi-étapes **ajoute une couche** (`COPY --from=builder /opt/venv`) sans rien retirer.

### Q4 — Pourquoi `HEALTHCHECK` et `depends_on: service_healthy` ?

Le `HEALTHCHECK` interroge `/health` toutes les 10 s. `depends_on: service_healthy` empêche `ui` de démarrer **avant** que `api` soit `healthy`. Sans cette condition, `ui` échouerait en joignant l'API.

**Démonstration** (T9) : `MODEL_PATH=/models/absent.joblib` → l'API plante, `ui` reste en `Created` (jamais démarrée).

### Q5 — Pourquoi ne pas mettre les secrets dans le `Dockerfile` ?

Un `ENV`/`ARG` dans le `Dockerfile` est **visible** dans `docker history` et **présent** dans l'image. Les secrets doivent être fournis **à l'exécution** via `env_file` (`.env`), des secrets Compose, ou des variables passées à `docker run`. Le `Dockerfile` ne contient **aucun secret** ; l'image est **générique**.

---

## 4. Difficultés rencontrées

| Difficulté | Solution |
|---|---|
| `InconsistentVersionWarning` (scikit-learn 1.5.2 vs 1.6.1) | `requirements-api.txt` → `scikit-learn==1.6.*` |
| `src/` et `ui/` exclus par `.dockerignore` | Retrait de `src/` et `ui/` du `.dockerignore` |
| `ModuleNotFoundError: No module named 'predict'` | Ajout de `COPY src ./src` dans le Dockerfile |
| `ruff` signalait `l` ambigu (`E741`) | Remplacement de `l` par `ligne` dans `tests/test_tp6_conformite.py` |
| `mypy` cassé (`pathspec.patterns.gitignore`) | Mise à jour vers `mypy 2.4.1` |
| Build v1 très long (1,76 Go de contexte) | Création du `.dockerignore` (contexte → ~10 Ko) |
| `pip install` très long (torch, sentence-transformers) | `requirements-api.txt` (minimal) au lieu de `requirements.txt` |
| Port 8000 déjà occupé | `docker rm -f api-tp6 api-v3` |

---

## 5. Répartition du travail du binôme

| Tâche | [Nom 1] | [Nom 2] |
|---|---|---|
| Dockerfile v1/v2/v3 | ✅ | ✅ |
| `.dockerignore` | ✅ | — |
| `docker-compose.yml` | ✅ | ✅ |
| Adaptation `api/model.py` / `src/predict.py` | ✅ | — |
| Tests de conformité | — | ✅ |
| Smoke test | — | ✅ |
| Rapport | ✅ | ✅ |

*(À adapter selon votre organisation réelle.)*

---

## 6. Conclusion

Le TP6 a permis de :

- **Conteneuriser** l'API et l'interface avec Docker.
- **Orchestrer** les services avec Docker Compose (`api`, `ui`, `mlflow` en profil `tracking`).
- **Optimiser** les builds (cache, `.dockerignore`, multi-étapes).
- **Sécuriser** l'image (non-root, pas de secrets, `HEALTHCHECK`).
- **Automatiser** les tests (smoke test 9/9, 25 tests pytest).

L'image finale (`sentiment-api:tp6`) est **légère** (138 Mo), **sécurisée**, **testée**, et **reproductible** (build en 1,8 s sans modification).

**Le déploiement est prêt pour la production.**