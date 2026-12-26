"""Offline UCI 572 benchmark. Run from the repository root."""
import hashlib
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer

SOURCE = "https://archive.ics.uci.edu/static/public/572/taiwanese+bankruptcy+prediction.zip"


def train():
    path = Path("data/tw.zip")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        import httpx
        path.write_bytes(fetch())
    if hashlib.sha256(path.read_bytes()).hexdigest() != "c346f5ad2618cb198e7ed8306cf2f31fe3bb2ec60acdbbe1736788d50f269aac":
        raise ValueError("Check UCI archive version")
    d = pd.read_csv(path)
    y = d.pop("Bankrupt?").to_numpy()
    assert d.shape == (6819,95) and y.sum() == 220 and not d.isna().any().any()
    x = d.to_numpy()
    results = {}
    records = []
    features = []
    for name, model in [
        ("logistic", make_pipeline(QuantileTransformer(output_distribution="normal",random_state=42),
                                   LogisticRegression(max_iter=2000))),
        ("lightgbm", LGBMClassifier(n_estimators=100,num_leaves=15,learning_rate=.05,
                                    random_state=42,n_jobs=2,verbosity=-1))]:
        scores = []
        for fold,(tr,te) in enumerate(StratifiedKFold(5,shuffle=True,random_state=42).split(x,y)):
            model.fit(x[tr],y[tr])
            p = model.predict_proba(x[te])[:,1]
            fpr,tpr,_ = roc_curve(y[te],p)
            order = np.argsort(-p,kind="stable")
            k = int(np.ceil(len(te)*.1))
            hits = int(y[te[order[:k]]].sum())
            scores.append(dict(auc=roc_auc_score(y[te],p),ap=average_precision_score(y[te],p),
                               ks=float(max(tpr-fpr)),reviewed=k,hits=hits))
            if name == "lightgbm":
                booster = model.booster_
                booster.save_model(f"data/fold{fold+1}.txt")
                contrib = booster.predict(x[te], pred_contrib=True, num_threads=2)
                np.testing.assert_allclose(contrib.sum(axis=1), booster.predict(
                    x[te], raw_score=True, num_threads=2), atol=1e-8)
                features.extend((int(i)+1, json.dumps(x[i].tolist())) for i in te)
                records.extend((int(te[i])+1,fold+1,float(p[i]),rank+1,int(y[te[i]]))
                               for rank,i in enumerate(order))
        results[name] = {"folds":scores,"mean":{key:float(np.mean([s[key] for s in scores]))
                          for key in ["auc","ap","ks"]},
                          "hits":sum(s["hits"] for s in scores),"reviewed":sum(s["reviewed"] for s in scores)}
    with sqlite3.connect("data/scores.db") as db:
        db.execute("CREATE TABLE IF NOT EXISTS scores(sample_id INTEGER PRIMARY KEY,fold INTEGER,score REAL,rank INTEGER,label INTEGER)")
        db.execute("DELETE FROM scores")
        db.executemany("INSERT INTO scores VALUES (?,?,?,?,?)",records)
        db.execute("CREATE TABLE IF NOT EXISTS features(sample_id INTEGER PRIMARY KEY, vector TEXT)")
        db.execute("DELETE FROM features")
        db.executemany("INSERT INTO features VALUES (?,?)", features)
    Path("data/names.json").write_text(json.dumps([c.strip() for c in d.columns]))
    Path("metrics.json").write_text(json.dumps(results,indent=2))
    from dashboard import build
    build()
    for name, r in results.items():
        print(name,r["mean"],r["hits"],r["reviewed"])


def fetch():
    import httpx
    r = httpx.get(SOURCE,follow_redirects=True,timeout=60)
    r.raise_for_status()
    return r.content


if __name__ == "__main__":
    train()
