import os
from functools import lru_cache
from pathlib import Path

import pandas as pd
import torch
from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "src/esm_model"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


@lru_cache(maxsize=1)
def load_model():
    weights = Path(os.getenv("REG_MODEL_PATH", ROOT / "script/model_weights/AMP2PAA_ESM2_650M.bin"))
    if not weights.is_file():
        raise FileNotFoundError(weights)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, model_max_length=20)
    config = AutoConfig.from_pretrained(MODEL_DIR, num_labels=4)
    model = AutoModelForSequenceClassification.from_config(config)
    state = torch.load(weights, map_location="cpu", weights_only=True)
    model.load_state_dict({k.replace("model.", "", 1): v for k, v in state.items()})
    print(f"Loaded {weights} on {DEVICE}")
    return tokenizer, model.to(DEVICE).eval()


def predict_sequences_regression_only_fast(sequences, batch_size):
    if isinstance(sequences, pd.DataFrame):
        sequences = sequences["Sequence"].astype(str).tolist()
    if not len(sequences):
        return pd.DataFrame(columns=["Sequence", "Ec", "Pa", "Sa", "Ef"])

    tokenizer, model = load_model()
    enc = tokenizer(
        sequences, return_tensors="pt", padding="max_length", truncation=True, max_length=20
    )
    torch.set_float32_matmul_precision("high")
    preds = []
    with torch.inference_mode(), torch.amp.autocast(
        "cuda", enabled=DEVICE.type == "cuda", dtype=torch.bfloat16
    ):
        for start in range(0, len(sequences), batch_size):
            batch = slice(start, start + batch_size)
            out = model(
                input_ids=enc["input_ids"][batch].to(DEVICE, non_blocking=True),
                attention_mask=enc["attention_mask"][batch].to(DEVICE, non_blocking=True),
            )
            preds.append(out.logits.float().cpu())

    values = torch.cat(preds).numpy()
    return pd.DataFrame({
        "Sequence": sequences,
        "Ec": values[:, 0],
        "Pa": values[:, 1],
        "Sa": values[:, 2],
        "Ef": values[:, 3],
    })
