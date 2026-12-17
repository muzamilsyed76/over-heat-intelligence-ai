import os, sys, json; root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, root)
import pandas as pd, joblib
from app import ml
df = pd.read_csv(sys.argv[1]) if len(sys.argv) > 1 else ml.demo()
keep = {}; result = ml.predict(ml.clean(df, ml.suggest(df.columns))[0], keep)
if result["status"] != "ok": sys.exit(result["status"])
os.makedirs(os.path.join(root, "models"), exist_ok=True)
joblib.dump(keep[result["best"]], os.path.join(root, "models", "model.joblib"))
with open(os.path.join(root, "models", "metrics.json"), "w") as f: json.dump(result, f, indent=2)
print("Saved", result["best"], "to models/")
