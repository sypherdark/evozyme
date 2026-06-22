# 🧬 EvoZyme — A Directed Evolution Simulator for PETase

> An interactive computational-biology web app that uses a **Genetic Algorithm** to
> "evolve" a more stable version of **PETase**, the enzyme that digests PET plastic.

EvoZyme is an educational tool built to demonstrate how the principles of
**molecular biology, genetics, and computational problem-solving** come together in
modern protein engineering. You start with a baseline enzyme sequence, and the app
breeds it across dozens of generations — mutating, scoring, and selecting — while
plotting how the enzyme's predicted stability improves over time.

> **Created by Lyna Saker** — a fresh high-school graduate passionate about
> computational biology and protein-engineering research. Lyna built EvoZyme to
> share her enthusiasm for this kind of science and to put her work out into the
> world for anyone to explore. This is her project. 🌱

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-red)
![Biopython](https://img.shields.io/badge/Science-Biopython-green)

---

## 🔬 The Biology Behind the Code

### What is Directed Evolution?
**Directed Evolution** is a laboratory technique — recognised with the **2018 Nobel
Prize in Chemistry** (Frances Arnold) — that mimics natural selection to engineer
improved proteins. Instead of waiting millions of years for evolution, scientists
run the cycle in days:

1. **Mutate** — create many randomly altered copies of a gene using *error-prone PCR*.
2. **Express & Score** — measure how well each variant's protein performs.
3. **Select** — keep only the highest-performing variants.
4. **Repeat** — breed the survivors and mutate again.

This is mathematically identical to a **Genetic Algorithm (GA)** in computer science,
which is exactly what EvoZyme implements.

### Why PETase?
**PET** (polyethylene terephthalate) is among the most common plastics on Earth —
bottles, food packaging, polyester fabric — and it can persist in the environment
for centuries. In 2016, researchers discovered the bacterium *Ideonella sakaiensis*,
which produces **PETase**, an enzyme that breaks PET back down into harmless building
blocks. The problem: natural PETase is **fragile and slow** at the high temperatures
used in industrial recycling. Engineering a **more stable** PETase is therefore a
major real-world research goal — and stability is exactly what EvoZyme rewards.

### How the "Fitness Score" works
A real lab measures fitness by how fast the enzyme actually degrades plastic. Since
we can't run a wet-lab experiment in a browser, EvoZyme uses a **simplified,
physics-inspired proxy for protein stability**, computed from the amino-acid sequence
with **Biopython's `ProtParam`** module. The score (0–100) blends three real
biochemical descriptors:

| Property | What it measures | Weight | Reward rule |
|---|---|---|---|
| **Instability Index** | Whether the protein stays folded *in vitro* (< 40 = stable) | 60% | Lower is better |
| **GRAVY** (Grand Average of Hydropathy) | Average hydrophobicity — drives the protein's hydrophobic core | 25% | Closest to a mild target (≈ −0.2) |
| **Isoelectric Point (pI)** | The pH of zero net charge; proteins are least soluble *at* their pI | 15% | Reward distance from the working pH (~8) |

> **⚠️ Honest limitation (important!):** A better physicochemical *stability* profile
> **correlates with** a more robust industrial enzyme, but it does **not** prove the
> variant digests PET faster — that requires laboratory validation. EvoZyme
> demonstrates the **algorithm of Directed Evolution**, not a validated activity
> prediction. Understanding and stating this limitation is part of the science.

---

## 🖥️ Features

- **Adjustable parameters** — mutation rate, number of generations, population size,
  and survival rate, all controllable from the sidebar.
- **Interactive Plotly chart** of fitness vs. generation (best & population average).
- **Before/after sequence comparison** highlighting every fixed mutation and its
  chemical effect (e.g. hydrophilic → hydrophobic).
- **Biochemical datasheet** for any sequence (instability index, GRAVY, pI, mass).
- **Reproducible runs** via a fixed random seed — good scientific practice.
- **CSV export** of the full generation-by-generation data.

---

## 📦 Installation

You need **Python 3.8 or newer**.

```bash
# 1. Clone this repository
git clone https://github.com/<your-username>/EvoZyme.git
cd EvoZyme

# 2. (Recommended) create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# 3. Install the dependencies
pip install -r requirements.txt
```

**Dependencies** (`requirements.txt`): `streamlit`, `biopython`, `pandas`, `plotly`.

---

## ▶️ Running the App

```bash
streamlit run app.py
```

Your browser will open at `http://localhost:8501`. Adjust the parameters in the
sidebar, press **🚀 Evolve!**, and watch the enzyme's fitness climb.

You can also run just the science engine from the command line to see a quick test:

```bash
python evolution.py
```

---

## 🗂️ Project Structure

```
EvoZyme/
├── app.py             # Streamlit user interface + educational content
├── evolution.py       # Core science: mutation, fitness scoring, the GA loop
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

The code is split so the **science (`evolution.py`)** can be read and tested
independently of the **interface (`app.py`)**. Both files are heavily commented to
explain the biology behind every calculation.

---

## 🧠 Concepts Demonstrated

- **Molecular biology:** amino-acid chemistry, protein stability, enzyme function.
- **Genetics:** mutation (error-prone PCR), selection pressure, inheritance.
- **Computer science:** genetic algorithms, fitness functions, elitism,
  exploration vs. exploitation.
- **Scientific computing:** Biopython, reproducibility, data visualisation.

---

## 📚 Further Reading

- Yoshida, S. *et al.* (2016). *A bacterium that degrades and assimilates
  poly(ethylene terephthalate).* **Science**.
- Arnold, F. H. (2018). *Directed Evolution: Bringing New Chemistry to Life.*
  Nobel Lecture.
- Biopython `ProtParam` documentation: https://biopython.org/

---

## 👩‍🔬 About the Author

**EvoZyme was created by Lyna Saker.**

Lyna is a fresh high-school graduate with a deep passion for computational biology,
genetics, and protein-engineering research. She built EvoZyme to share her love of
this field and to make her work openly available for anyone in the world to explore,
learn from, and enjoy. If this project sparks your curiosity about how we might one
day engineer enzymes to fight plastic pollution, then it has done its job. 🌍♻️

---

*Built by Lyna Saker as a portfolio project for a Molecular Biotechnology application.
EvoZyme is an educational simulation, not a laboratory-grade enzyme-design tool.*
