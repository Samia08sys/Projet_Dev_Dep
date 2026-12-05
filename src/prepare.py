"""Découpe les données en train et test."""
import argparse

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    with open("params.yaml", "r") as f:
        params = yaml.safe_load(f)["prepare"]

    df = pd.read_csv(args.input)
    train_df, test_df = train_test_split(
        df, test_size=params["test_size"], random_state=params["seed"], stratify=df["label"]
    )
    
    # On crée le dossier de sortie
    import os
    os.makedirs(args.output, exist_ok=True)
    
    train_df.to_csv(f"{args.output}/train.csv", index=False)
    test_df.to_csv(f"{args.output}/test.csv", index=False)
    print(f"train : {len(train_df)} avis, test : {len(test_df)} avis -> {args.output}")

if __name__ == "__main__":
    main()