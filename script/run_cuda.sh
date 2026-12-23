#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/.."

export CUDA_VISIBLE_DEVICES=0
export INPUT_CSV="dataset/PAA_formulas/N3_L13/test.csv"
export OUTPUT_CSV="dataset/predict/N3_L13/test.csv"
export REG_MODEL_PATH="script/model_weights/AMP2PAA_ESM2_650M.bin"

python -u -m script.sequence_predict
