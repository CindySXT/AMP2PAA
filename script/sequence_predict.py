import os
import random
import re
import time
from pathlib import Path

import pandas as pd
from transformers import logging

from src.predict import predict_sequences_regression_only_fast

logging.set_verbosity_error()
ROOT = Path(__file__).resolve().parents[1]


def parse_distribution_str(distribution):
    distribution = distribution.strip()
    if not distribution:
        return {}
    parts = [p.strip() for p in distribution.split(";") if p.strip()]
    distribution_d = {}
    for p in parts:
        m = re.match(r"^\s*([A-Z])\s*:\s*(\d+)\s*$", p)
        if m:
            aa = m.group(1)
            cnt = int(m.group(2))
            distribution_d[aa] = distribution_d.get(aa, 0) + cnt
    return distribution_d

def _unique_permutations_multiset(formula):
    formula = sorted(formula)
    n = len(formula)
    yield ''.join(formula)
    while True:
        i = n - 2
        while i >= 0 and formula[i] >= formula[i+1]:
            i -= 1
        if i < 0:
            return
        j = n - 1
        while formula[j] <= formula[i]:
            j -= 1
        formula[i], formula[j] = formula[j], formula[i]
        formula[i+1:] = reversed(formula[i+1:])
        yield ''.join(formula)

def _all_sequences_from_distribution(distribution_d):
    formula = []
    for aa, cnt in distribution_d.items():
        formula.extend([aa] * cnt)
    yield from _unique_permutations_multiset(formula)

def _sample_sequences_from_distribution(distribution, seed, max_trials):

    random.seed(seed)
    bag = []
    for aa, cnt in distribution.items():
        bag.extend([aa] * cnt)
    seen, samples = set(), []
    while len(samples) < max_trials:
        arr = list(bag)
        random.shuffle(arr)
        s = ''.join(arr)
        if s not in seen:
            seen.add(s)
            samples.append(s)
    return samples

def predict_with_esm2(distribution_str, theoretical_sequences, batch_size, max_samples, seed):
    distribution_d = parse_distribution_str(distribution_str)
    if theoretical_sequences <= max_samples:
        sequences = list(_all_sequences_from_distribution(distribution_d))
    elif theoretical_sequences <= 5 * max_samples:
        all_seq = list(_all_sequences_from_distribution(distribution_d))
        random.seed(seed)
        sequences = random.sample(all_seq, k=max_samples)
    else:
        sequences = _sample_sequences_from_distribution(distribution_d, seed=seed, max_trials=max_samples)

    res = predict_sequences_regression_only_fast(sequences, batch_size)
    means = {name: float(res[name].mean()) for name in ("Ec", "Pa", "Sa", "Ef")}
    return {
        "theoretical_count": theoretical_sequences,
        "predicted_count": len(res),
        **{f"{name}_log2": value for name, value in means.items()},
        **{f"{name}_MIC": 2 ** value for name, value in means.items()},
    }, res


def process_recipe_csv_fast(
    input_csv, output_csv, batch_size=256, max_samples=50000, seed=42,
    save_per_formula_sequences=False, per_formula_dir=None,
):
    df = pd.read_csv(input_csv)
    rows = []
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    if save_per_formula_sequences:
        out_dir = Path(per_formula_dir or f"{os.path.splitext(output_csv)[0]}_per_formula")
        out_dir.mkdir(parents=True, exist_ok=True)

    for idx, row in enumerate(df.itertuples(index=False)):
        component = str(row.component)
        distribution = str(row.distribution)
        print(f"[{idx + 1}/{len(df)}] {component} ({distribution})")
        summary, results = predict_with_esm2(
            distribution, int(float(row.theoretical_sequences)), batch_size, max_samples, seed
        )
        rows.append({"component": component, "distribution": distribution, **summary})
        if len(rows) % 500 == 0:
            pd.DataFrame(rows).to_csv(output_csv, index=False)
        if save_per_formula_sequences and not results.empty:
            name = re.sub(r"[^A-Za-z0-9_]+", "_", component) or f"comp_{idx}"
            results.to_csv(out_dir / f"{name}_{idx}.csv", index=False)

    output = pd.DataFrame(rows)
    output.to_csv(output_csv, index=False)
    return output


if __name__ == "__main__":
    start = time.time()
    input_csv = os.getenv("INPUT_CSV", ROOT / "dataset/PAA_formulas/N3_L13/test.csv")
    output_csv = os.getenv("OUTPUT_CSV", ROOT / "dataset/predict/N3_L13/test.csv")
    process_recipe_csv_fast(input_csv, output_csv, batch_size=512)
    print(f"Saved {output_csv} in {time.time() - start:.1f}s")
