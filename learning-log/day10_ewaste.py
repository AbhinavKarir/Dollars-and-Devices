from pathlib import Path
ROOT = Path(__file__).resolve().parents[0]
import pandas as pd
ew = pd.read_csv((ROOT / "data/raw/bank_ewaste.csv"))
print(ew.shape)
print(ew.head())
