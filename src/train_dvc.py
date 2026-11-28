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

    train_df = pd.read_csv(f"{args.input}/train.csv")
    test_df = pd.read_csv(f"{args.input}/test.csv")

    mlflow.set_experiment("sentiment-app")
    
    with mlflow.start_run() as run:
        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, params["ngram_max"]), min_df=params["min_df"])),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=params["seed"]))
        ])
        
        pipeline.fit(train_df["review"], train_df["label"])
        
        y_pred = pipeline.predict(test_df["review"])
        f1 = f1_score(test_df["label"], y_pred, average="macro")
        
        os.makedirs(args.output, exist_ok=True)
        joblib.dump(pipeline, f"{args.output}/sentiment.joblib")
        
        metrics = {"f1_macro": round(f1, 4)}
        with open(f"{args.output}/metrics.json", "w") as f:
            json.dump(metrics, f, indent=2)
            
        mlflow.log_params(params)
        mlflow.log_metric("f1_macro", f1)
        mlflow.sklearn.log_model(pipeline, "model")
        
        print(f"F1 macro (test) : {f1:.4f} | run MLflow : {run.info.run_id}")

if __name__ == "__main__":
    main()