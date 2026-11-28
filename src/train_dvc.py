"""Entraîne le modèle avec MLflow et sauvegarde les métriques."""
import argparse
import json
import os

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    with open("params.yaml", "r") as f:
        params = yaml.safe_load(f)["train"]

    # Récupérer les paramètres passés par MLflow s'ils existent
    if mlflow.active_run():
        params_mlflow = mlflow.active_run().data.params
        ngram_max = int(params_mlflow.get("ngram_max", params["ngram_max"]))
        min_df = int(params_mlflow.get("min_df", params["min_df"]))
    else:
        ngram_max = params["ngram_max"]
        min_df = params["min_df"]

    train_df = pd.read_csv(f"{args.input}/train.csv")
    test_df = pd.read_csv(f"{args.input}/test.csv")

    mlflow.set_experiment("sentiment-app")
    
    with mlflow.start_run() as run:
        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, ngram_max), min_df=min_df)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=params["seed"]))
        ])
        
        pipeline.fit(train_df["review"], train_df["label"])
        
        y_pred = pipeline.predict(test_df["review"])
        f1 = f1_score(test_df["label"], y_pred, average="macro")
        
        os.makedirs(args.output, exist_ok=True)
        joblib.dump(pipeline, f"{args.output}/sentiment.joblib")
        
        metrics = {
            "source": "demo",
            "f1_macro": round(f1, 4),
            "accuracy": round((y_pred == test_df["label"]).mean(), 4),
            "recall_negative": round(f1_score(test_df["label"], y_pred, pos_label="negative", average="binary"), 4),
            "n_train": len(train_df),
            "n_test": len(test_df),
        }
        with open(f"{args.output}/metrics.json", "w") as f:
            json.dump(metrics, f, indent=2)
            
        # MLflow logue déjà les paramètres passés via -P. On ne les re-logge pas.
        # On logue seulement le seed, qui n'est pas passé par MLflow.
        mlflow.log_param("seed", params["seed"])
        mlflow.log_metric("f1_macro", f1)
        mlflow.sklearn.log_model(pipeline, "model")
        
        print(f"F1 macro (test) : {f1:.4f} | run MLflow : {run.info.run_id}")

if __name__ == "__main__":
    main()