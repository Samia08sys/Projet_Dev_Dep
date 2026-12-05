# Journal des changements

## [1.0.0] - 2026-11-14

### Ajouté
- Paquet Python `sentiment-app` installable via `pip`.
- Commande `sentiment` pour classer un avis en ligne de commande.
- Modèle TF-IDF / Régression logistique embarqué dans la roue.
- Tests du paquet installé (`tests/test_paquet.py`).
- Vérificateur de livrable (`scripts/verifier_livrable.py`).

### Limites connues
- Le modèle est entraîné sur des données de démonstration (290 avis).
- Les performances sur des avis d'autres domaines ne sont pas garanties.
- La désérialisation d'un fichier Joblib doit être faite avec confiance.