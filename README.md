# AMP2PAA

AMP2PAA predicts the minimum inhibitory concentration (MIC) of a poly(amino acid) (PAA) formula against four bacterial targets. Each formula specifies how many residues of each amino acid are present. AMP2PAA generates sequences that match those counts, runs a fine-tuned ESM-2 model on each sequence, and reports one row of predictions per formula.

Start with the [19-formula example](dataset/PAA_formulas/N3_L13/test.csv). Once you have checked the output, you can run the [full N3_L13 library](#run-the-full-library) or [use your own formulas](#prepare-your-own-csv).

## Set up the environment

Run all commands from the repository root, the directory containing `script/`, `src/`, and `dataset/`. If you already have a compatible environment, activate it and continue to [model weights](#model-weights).

### Tested configurations

Predictions have been run successfully on both systems below. The memory figures show total GPU capacity. Minimum memory requirements have not been measured.

| Component | Linux server | Windows workstation |
| --- | --- | --- |
| Operating system | Ubuntu 22.04.5 LTS | Windows |
| GPU | NVIDIA GeForce RTX 4090 | NVIDIA GeForce RTX 5080 |
| GPU memory | 23.52 GiB | 15.92 GiB |
| Python | 3.9.24 | 3.9.24 |
| PyTorch | 2.8.0+cu126 | 2.8.0+cu128 |
| CUDA used to build PyTorch | 12.6 | 12.8 |
| cuDNN version reported by PyTorch | 91002 | 91002 |
| Transformers | 4.33.0 | 4.33.0 |
| NumPy | 2.0.2 | 1.26.4 |
| pandas | 2.3.3 | 2.3.3 |
| tqdm | 4.67.1 | 4.67.1 |

### Create the environment

With Conda installed, run the commands for your operating system from the repository root. The first command downloads and installs the dependencies. In later sessions, run only `conda activate amp2paa`. Obtain the [model weights](#model-weights) separately.

**Linux (CUDA 12.6)** · [environment_linux.yml](environment_linux.yml)

```bash
conda env create -f environment_linux.yml
conda activate amp2paa
```

**Windows (CUDA 12.8)** · [environment_windows.yml](environment_windows.yml)

```powershell
conda env create -f environment_windows.yml
conda activate amp2paa
```

Check whether PyTorch can access your GPU.

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

If the last value is `False`, AMP2PAA will use the CPU. Inference may take considerably longer.

## Model weights

AMP2PAA requires one checkpoint for inference. Download `AMP2PAA_ESM2_650M.bin` (about 2.61 GB) from [Figshare (DOI: 10.6084/m9.figshare.35479966)](https://doi.org/10.6084/m9.figshare.35479966) and save it at the following path relative to the repository root.

```text
script/model_weights/AMP2PAA_ESM2_650M.bin
```

This checkpoint contains the full fine-tuned ESM-2 model and the regression head for all four targets. You do not need to download the original ESM-2 weights (`pytorch_model.bin`).

Keep the configuration and tokenizer files in `src/esm_model/`. AMP2PAA builds the model from `config.json` and loads the checkpoint locally.

## Run the example

Both commands read `dataset/PAA_formulas/N3_L13/test.csv` and write `dataset/predict/N3_L13/test.csv` by default. **Running the example again overwrites the output file.**

**Linux**

```bash
bash script/run_cuda.sh
```

The [launch script](script/run_cuda.sh) selects GPU 0 and prints progress in the terminal.

**Windows PowerShell**

```powershell
python -u -m script.sequence_predict
```

### Check the output

Wait for the terminal to print `Saved` followed by the output path. The CSV should contain 19 data rows. For the first formula, `I:1; W:1; R:11`, both sequence counts should be 156. In the reference run, `Ec_log2` was approximately 7.607 and `Ec_MIC` was approximately 194.92.

| Column | Meaning |
| --- | --- |
| `component`, `distribution` | Amino acid codes and residue counts from the input |
| `theoretical_count` | Number of distinct sequences possible for this formula |
| `predicted_count` | Number of sequences evaluated by the model |
| `Ec_log2`, `Pa_log2`, `Sa_log2`, `Ef_log2` | Mean predicted log₂ MIC across evaluated sequences for each target |
| `Ec_MIC`, `Pa_MIC`, `Sa_MIC`, `Ef_MIC` | Geometric mean of the predicted MIC values for each target |

For each target, AMP2PAA raises 2 to the power of the corresponding mean log₂ MIC. These values are model predictions.

## Run the full library

The [N3_L13 library](dataset/PAA_formulas/N3_L13/results_N3_L13.csv) contains **75,240 formulas**. Each uses three distinct amino acids and has a total length of 13 residues. There are 1,140 possible sets of three amino acids and 66 ways to distribute 13 residues among each set.

Despite its filename, `results_N3_L13.csv` is the complete **input** table. It contains no MIC predictions. Use the Python module directly to specify input and output paths without editing the Linux launch script.

**Linux**

```bash
INPUT_CSV=dataset/PAA_formulas/N3_L13/results_N3_L13.csv \
OUTPUT_CSV=dataset/predict/N3_L13/full_predictions.csv \
python -u -m script.sequence_predict
```

**Windows PowerShell**

```powershell
$env:INPUT_CSV = "dataset/PAA_formulas/N3_L13/results_N3_L13.csv"
$env:OUTPUT_CSV = "dataset/predict/N3_L13/full_predictions.csv"
python -u -m script.sequence_predict
```

PowerShell retains these variables for the current session. To restore the example paths, run `Remove-Item Env:INPUT_CSV, Env:OUTPUT_CSV`.

> **Running in batches**  
> For shorter jobs, split the full table by rows into smaller CSV files. Keep the header in each file and assign a distinct output path to each job. The program saves accumulated results every 500 formulas and again at completion. Restarting a job processes its input from the first row.

## Prepare your own CSV

Save your formulas as a CSV file with the following header and one formula per row. Replace the input and output paths in the commands above with your own paths.

```csv
component,distribution,theoretical_sequences
IWR,I:1; W:1; R:11,156
```

- `component` lists the amino acids using one-letter codes.
- `distribution` gives the number of residues for each code. Separate entries with semicolons.
- `theoretical_sequences` gives the number of distinct arrangements. Divide the factorial of the total length by the product of the factorials of the individual counts. For this example, `13! / (1! × 1! × 11!) = 156`.

Check the sequence count before running. AMP2PAA uses it to decide whether to enumerate all arrangements or sample up to 50,000 distinct sequences per formula. The default random seed is 42 and the inference batch size is 512. The tokenizer truncates inputs beyond 20 tokens, including special tokens.

