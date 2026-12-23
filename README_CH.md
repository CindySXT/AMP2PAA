# AMP2PAA

[English guide](README.md)

AMP2PAA 根据聚氨基酸（PAA）配方预测四种细菌的最低抑菌浓度（MIC）。每行输入描述一种氨基酸组成，程序生成符合该组成的序列，用微调后的 ESM-2 模型逐条预测，再将结果汇总为每种配方一行。

首次使用时，建议先运行[示例文件](dataset/PAA_formulas/N3_L13/test.csv)中的 19 条配方，再换成自己的数据。

[N3_L13 配方库](dataset/PAA_formulas/N3_L13/) 收录了由 3 种氨基酸组成、总长度为 13 的全部 **75,240 条配方**，涵盖 1,140 种氨基酸组合，每种组合有 66 种数量分配。[results_N3_L13.csv](dataset/PAA_formulas/N3_L13/results_N3_L13.csv) 是完整的配方输入表，不含 MIC 预测值。

> **分批预测提示**：如需分批预测，可根据可用算力和预计运行时间，自行将总表按行拆分为多个 CSV 文件。每份文件都应保留原始表头，并为每批预测指定不同的输出文件名，避免覆盖已有结果。

## 1. 准备运行环境

下载并解压项目，在包含 `README.md`、`script/` 和 `src/` 的项目根目录打开终端。以下命令均在该目录执行。

如果已有可用环境，激活后可直接进入第 2 步。以下两套环境均已成功运行预测。表中的显存为 PyTorch 读取的设备总容量，实际运行所需的最低显存尚未测定。

| 配置项 | Linux 服务器 | Windows 本地 |
| --- | --- | --- |
| 操作系统 | Ubuntu 22.04.5 LTS | Windows |
| GPU | NVIDIA GeForce RTX 4090 | NVIDIA GeForce RTX 5080 |
| 显存 | 23.52 GiB | 15.92 GiB |
| Python | 3.9.24 | 3.9.24 |
| PyTorch | 2.8.0+cu126 | 2.8.0+cu128 |
| CUDA（PyTorch 编译版本） | 12.6 | 12.8 |
| cuDNN（PyTorch 返回值） | 91002 | 91002 |
| Transformers | 4.33.0 | 4.33.0 |
| NumPy | 2.0.2 | 1.26.4 |
| pandas | 2.3.3 | 2.3.3 |
| tqdm | 4.67.1 | 4.67.1 |

### 创建环境

安装 Conda 后，在项目根目录选择与操作系统对应的一组命令。首次创建环境时需要联网下载依赖。以后只需运行 `conda activate amp2paa`。模型权重需另行准备，见第 2 步。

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

### 检查 GPU

检查 PyTorch 能否使用 GPU。

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

输出末尾的 `True` 表示 GPU 可用。如果显示 `False`，程序会使用 CPU，运行时间可能较长。请检查 NVIDIA 驱动和 PyTorch 安装版本。

## 2. 放置模型权重

仓库不包含 `.bin` 权重文件。请向项目维护者获取以下两个文件，保留原文件名并放到对应位置。

| 文件路径 | 用途 |
| --- | --- |
| `src/esm_model/pytorch_model.bin` | ESM-2 基础模型 |
| `script/model_weights/multitask_esm2_cv900.bin` | 训练好的四输出回归模型 |

请保留 `src/esm_model/` 中的配置和词表文件。两个权重文件合计约 5.2 GB。

## 3. 运行示例

根据操作系统选择一条命令。两个入口默认读取 `dataset/PAA_formulas/N3_L13/test.csv`，并将结果写入 `dataset/predict/N3_L13/test.csv`。**再次运行会覆盖同名输出文件。**

### Linux

```bash
bash script/run_cuda.sh
```

脚本默认选择 GPU 0，在当前终端显示进度。使用其他 GPU 时，请修改 [run_cuda.sh](script/run_cuda.sh) 中的 `CUDA_VISIBLE_DEVICES`。

### Windows PowerShell

```powershell
python -u -m script.sequence_predict
```

如果之前设置过 `INPUT_CSV`、`OUTPUT_CSV` 或 `REG_MODEL_PATH`，Python 会优先使用这些环境变量。要恢复默认设置，可打开新的 PowerShell 终端，重新激活环境后运行。

## 4. 检查结果

终端显示 `[19/19]` 后，等待出现 `Saved` 和输出路径，再打开结果 CSV。示例应包含 19 行数据。第一行配方为 `I:1; W:1; R:11`，理论序列数和实际预测数均为 156。

| 输出列 | 含义 |
| --- | --- |
| `component`、`distribution` | 输入配方的氨基酸种类和数量 |
| `theoretical_count` | 该配方可形成的不同序列总数 |
| `predicted_count` | 实际参与预测的序列数 |
| `Ec_log2`、`Pa_log2`、`Sa_log2`、`Ef_log2` | 各菌种在所有参与预测序列上的平均 log₂ MIC |
| `Ec_MIC`、`Pa_MIC`、`Sa_MIC`、`Ef_MIC` | 以 2 为底对相应平均值取幂，得到预测 MIC 的几何平均值 |

例如，示例第一行的 `Ec_log2` 约为 7.607，对应的 `Ec_MIC` 约为 194.92。这些数值是模型预测结果。

## 5. 使用自己的配方

将以下内容保存为 `dataset/PAA_formulas/my_formulas.csv`。每行一种配方，保留英文表头、冒号和分号。

```csv
component,distribution,theoretical_sequences
IWR,I:1; W:1; R:11,156
```

- `component` 列出氨基酸的单字母代码。
- `distribution` 指定每种氨基酸的数量。示例中 I 和 W 各 1 个，R 有 11 个，总长度为 13。
- `theoretical_sequences` 填写不同排列的总数。计算方法为总长度的阶乘除以各组分数量阶乘的乘积。示例为 `13! / (1! × 1! × 11!) = 156`。

请核对理论序列数，程序会据此选择枚举或采样。默认每种配方最多预测 50,000 条不同序列，随机种子为 42，推理批量为 512。分词长度上限为 20，包含特殊标记，超长输入会被截断。

### Linux

直接调用 Python 模块可为本次运行指定路径，无需修改启动脚本。

```bash
INPUT_CSV=dataset/PAA_formulas/my_formulas.csv \
OUTPUT_CSV=dataset/predict/my_results.csv \
python -u -m script.sequence_predict
```

### Windows PowerShell

```powershell
$env:INPUT_CSV = "dataset/PAA_formulas/my_formulas.csv"
$env:OUTPUT_CSV = "dataset/predict/my_results.csv"
python -u -m script.sequence_predict
```

运行结束后，在 `dataset/predict/my_results.csv` 查看结果。

