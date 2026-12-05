"""Promeut le meilleur run MLflow dans le registre."""
import sys

import mlflow
import yaml
from mlflow.tracking import MlflowClient


def main():
    # 1. Lire le seuil depuis params.yaml
    with open("params.yaml", "r") as f:
        params = yaml.safe_load(f)
    seuil = params["promote"]["min_f1"]
    
    # 2. Chercher l'expérience et le meilleur run
    client = MlflowClient()
    experiment = client.get_experiment_by_name("sentiment-app")
    
    if not experiment:
        print("Expérience 'sentiment-app' introuvable.")
        sys.exit(1)
        
    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=["metrics.f1_macro DESC"],
        max_results=1
    )
    
    if not runs:
        print("Aucun run trouvé.")
        sys.exit(1)
        
    best_run = runs[0]
    f1 = best_run.data.metrics.get("f1_macro", 0)
    
    # 3. Comparer au seuil
    if f1 < seuil:
        print(f"Refusé : F1 {f1:.4f} < seuil {seuil} (run {best_run.info.run_id})")
        sys.exit(1)
        
    # 4. Enregistrer le modèle et poser l'alias
    model_uri = f"runs:/{best_run.info.run_id}/model"
    result = mlflow.register_model(model_uri, "sentiment")
    
    client.set_registered_model_alias("sentiment", "champion", result.version)
    
    print(f"Promu : version {result.version} (F1 {f1:.4f}, run {best_run.info.run_id})")
    sys.exit(0)

if __name__ == "__main__":
    main()