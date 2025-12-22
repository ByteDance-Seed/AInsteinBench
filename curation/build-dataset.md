# Build Dataset & Report Generation

This document describes the **dataset construction and report generation pipeline**
used in the SWE-bench evaluation framework. It is intended for contributors who want
to reproduce benchmark artifacts, extend the dataset with scientific meaningful problems.

---

## Introduction

Scientific Coding Bench is designed to evaluate a model’s ability to perform realistic scientific coding tasks. We encourage researchers and scientific software developers to contribute meaningful, well-posed scientific issues that reflect authentic challenges in scientific research.

The build-dataset pipeline serves two main purposes:

1. **Dataset construction**
   - Collecting, filtering, and normalizing task instances
   - Ensuring reproducibility and consistency across runs
2. **Report generation**
   - Aggregating model outputs
   - Computing evaluation metrics
   - Producing human-readable and machine-consumable reports

This module focuses on the **post-processing stage** of SWE-bench, bridging raw model
outputs and final evaluation artifacts.

---

## Getting Started

###  Install multi-swe-bench as a module:

```bash

cd multi-swe-bench
pip install -e .   # Install multi-swe-bench as a module.
cd ..
```

###  Crawl Data from github:

Use your interested repository, download all Pull Requests available

```bash

python -m multi_swe_bench.collect.get_pipeline   --out_dir <Output Directory>    --org  <Orginazation>       --repo <Repository>   --tokens <Your github tokens>
```

For example, you would like to download Qiskit/qiskit

```bash

python -m multi_swe_bench.collect.get_pipeline   --out_dir qiskit/    --org  Qiskit       --repo qiskit       --tokens <Your github tokens>
```