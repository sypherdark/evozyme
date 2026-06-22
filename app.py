"""
app.py — EvoZyme 🧬
====================
A Streamlit web app that simulates **Directed Evolution** of the plastic-eating
enzyme **PETase**, using a Genetic Algorithm.

All of the science lives in `evolution.py`; this file is purely the user interface
and the educational text. Run it with:

    streamlit run app.py
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from evolution import (
    DEFAULT_PETASE_FRAGMENT,
    AMINO_ACIDS,
    calculate_fitness,
    classify_amino_acid,
    run_evolution,
)


# =================================================================================
# PAGE CONFIG
# =================================================================================
st.set_page_config(
    page_title="EvoZyme · Directed Evolution Simulator",
    page_icon="🧬",
    layout="wide",
)


# =================================================================================
# SIDEBAR — experiment controls
# =================================================================================
with st.sidebar:
    st.title("🧬 EvoZyme")
    st.caption("Directed Evolution of a plastic-degrading enzyme")

    st.header("⚙️ Experiment Parameters")

    mutation_rate_pct = st.slider(
        "Mutation Rate (%)",
        min_value=1, max_value=25, value=5, step=1,
        help="Chance that each amino acid is randomly changed each generation. "
             "Models the error rate of error-prone PCR. Low = careful refinement, "
             "high = wild exploration (and more risk of breaking good variants).",
    )

    generations = st.slider(
        "Number of Generations",
        min_value=10, max_value=200, value=50, step=10,
        help="How many rounds of mutate → score → select to run. "
             "More generations = more time for fitness to climb.",
    )

    population_size = st.slider(
        "Population Size",
        min_value=20, max_value=300, value=100, step=20,
        help="How many enzyme variants exist in each generation. "
             "A bigger population explores more of 'sequence space' per round.",
    )

    survival_pct = st.slider(
        "Survival Rate (Top %)",
        min_value=5, max_value=50, value=10, step=5,
        help="The fittest fraction that survives to breed the next generation. "
             "Classic Directed Evolution keeps roughly the top 10%.",
    )

    use_seed = st.checkbox(
        "Reproducible run (fix random seed)", value=True,
        help="Fixing the seed makes the experiment repeatable — rerun and get the "
             "exact same curve. Good scientific practice!",
    )
    seed = 42 if use_seed else None

    st.divider()
    st.caption("Built with Streamlit + Biopython. An educational model, "
               "not a lab-grade activity predictor.")
    st.caption("👩‍🔬 Created by **Lyna Saker**")


# =================================================================================
# HEADER + INTRO
# =================================================================================
st.title("EvoZyme: Evolving a Plastic-Eating Enzyme 🧫")

st.markdown(
    """
    **What if we could *evolve* a better enzyme to recycle plastic — in a simulation?**

    This tool mimics **Directed Evolution**, the Nobel-Prize-winning technique
    (Frances Arnold, 2018) that breeds improved proteins by imitating natural
    selection in the lab. We start with **PETase** — a real enzyme that breaks down
    PET, the plastic in drink bottles — and let a **Genetic Algorithm** search for
    variants with a more stable physicochemical profile.
    """
)

# --- Two educational expanders -------------------------------------------------
col_intro_1, col_intro_2 = st.columns(2)

with col_intro_1:
    with st.expander("🔬 What is Directed Evolution?", expanded=False):
        st.markdown(
            """
            Directed Evolution copies what nature does over millions of years and
            squeezes it into days, using four repeating steps:

            1. **Mutate** — make many randomly altered copies of a gene
               (in the lab: *error-prone PCR*).
            2. **Express & Score** — measure how well each variant's protein performs.
            3. **Select** — keep only the best performers.
            4. **Repeat** — breed the winners and mutate again.

            Each cycle nudges the population toward higher performance — the same
            logic as a **Genetic Algorithm** in computer science.
            """
        )

with col_intro_2:
    with st.expander("♻️ Why does PETase matter?", expanded=False):
        st.markdown(
            """
            **PET** (polyethylene terephthalate) is one of the world's most common
            plastics — bottles, packaging, polyester clothing — and it lingers in the
            environment for centuries.

            In 2016, scientists discovered *Ideonella sakaiensis*, a bacterium that
            evolved **PETase**, an enzyme that digests PET back into its harmless
            building blocks. The dream: industrial enzymes that recycle plastic
            cleanly. The catch: natural PETase is fragile and slow at the high
            temperatures used in recycling — so making it **more stable** is a major
            research goal. That is exactly what we reward here.
            """
        )

st.divider()


# =================================================================================
# INPUT — the starting enzyme sequence
# =================================================================================
st.subheader("1️⃣ Choose your starting enzyme")

sequence_input = st.text_area(
    "Baseline amino-acid sequence (one-letter code, 20 standard amino acids):",
    value=DEFAULT_PETASE_FRAGMENT,
    height=110,
    help="This is the 'wild-type' enzyme the algorithm will try to improve. "
         "The default is a simplified PETase fragment.",
)

# Clean and validate the input before doing anything else.
sequence = "".join(sequence_input.split()).upper()
invalid_chars = sorted({aa for aa in sequence if aa not in AMINO_ACIDS})

if not sequence:
    st.warning("Please enter an amino-acid sequence to begin.")
    st.stop()

if invalid_chars:
    st.error(
        f"❌ Invalid amino-acid letter(s): **{', '.join(invalid_chars)}**. "
        f"Use only the 20 standard amino acids: {', '.join(AMINO_ACIDS)}."
    )
    st.stop()

# Show the baseline enzyme's biochemical "datasheet".
baseline = calculate_fitness(sequence)
st.markdown(f"**Sequence length:** {len(sequence)} amino acids")

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Baseline Fitness", f"{baseline.score:.1f}")
m2.metric("Instability Index", f"{baseline.instability_index:.1f}",
          help="< 40 is predicted stable. Lower is better.")
m3.metric("GRAVY", f"{baseline.gravy:.2f}",
          help="Average hydrophobicity (Kyte–Doolittle).")
m4.metric("Isoelectric Point", f"{baseline.isoelectric_point:.2f}",
          help="pH of zero net charge.")
m5.metric("Mol. Weight", f"{baseline.molecular_weight/1000:.1f} kDa")

st.divider()


# =================================================================================
# RUN THE SIMULATION
# =================================================================================
st.subheader("2️⃣ Run the evolution")

run_clicked = st.button("🚀 Evolve!", type="primary", use_container_width=True)

if run_clicked:
    progress_bar = st.progress(0.0, text="Starting evolution…")

    def update_progress(gen, total):
        progress_bar.progress(gen / total, text=f"Generation {gen} / {total}")

    # Call the science module (see evolution.py for the heavily-commented logic).
    result = run_evolution(
        starting_sequence=sequence,
        generations=generations,
        population_size=population_size,
        mutation_rate=mutation_rate_pct / 100.0,
        survival_fraction=survival_pct / 100.0,
        seed=seed,
        progress_callback=update_progress,
    )
    progress_bar.empty()

    # Stash in session_state so results survive Streamlit reruns (e.g. tab switches).
    st.session_state["result"] = result


# =================================================================================
# RESULTS
# =================================================================================
if "result" in st.session_state:
    result = st.session_state["result"]
    history_df = pd.DataFrame([
        {
            "Generation": g.generation,
            "Best Fitness": g.best_score,
            "Average Fitness": g.average_score,
        }
        for g in result.history
    ])

    st.subheader("3️⃣ Results")

    start_score = result.starting_report.score
    final_score = result.final_report.score
    improvement = final_score - start_score

    r1, r2, r3 = st.columns(3)
    r1.metric("Starting Fitness", f"{start_score:.1f}")
    r2.metric("Evolved Fitness", f"{final_score:.1f}")
    r3.metric("Improvement", f"{improvement:+.1f}",
              delta=f"{(improvement / start_score * 100) if start_score else 0:+.1f}%")

    # --- The evolutionary-progress chart --------------------------------------
    st.markdown("#### 📈 Evolutionary Progress")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=history_df["Generation"], y=history_df["Best Fitness"],
        mode="lines", name="Best in generation",
        line=dict(width=3),
    ))
    fig.add_trace(go.Scatter(
        x=history_df["Generation"], y=history_df["Average Fitness"],
        mode="lines", name="Population average",
        line=dict(width=2, dash="dot"),
    ))
    fig.add_hline(
        y=start_score, line_dash="dash", line_color="gray",
        annotation_text="Starting fitness", annotation_position="bottom right",
    )
    fig.update_layout(
        xaxis_title="Generation",
        yaxis_title="Fitness Score (0–100)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=40, b=40),
        height=440,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "The **best** line never drops because of *elitism* — the single fittest "
        "variant is always carried into the next generation unchanged. The "
        "**average** line shows the whole population catching up as good mutations "
        "spread."
    )

    # --- Before/after sequence comparison -------------------------------------
    st.markdown("#### 🧬 Optimized Sequence")

    tab_seq, tab_props, tab_data = st.tabs(
        ["Sequence comparison", "Property changes", "Raw generation data"]
    )

    with tab_seq:
        st.markdown("**Starting (wild-type) sequence:**")
        st.code(result.starting_sequence, language=None)
        st.markdown("**Evolved sequence:**")
        st.code(result.final_sequence, language=None)

        # Highlight which positions changed and the chemistry of the change.
        changes = []
        for i, (old, new) in enumerate(
            zip(result.starting_sequence, result.final_sequence), start=1
        ):
            if old != new:
                changes.append({
                    "Position": i,
                    "From": f"{old} ({classify_amino_acid(old)})",
                    "To": f"{new} ({classify_amino_acid(new)})",
                })
        if changes:
            st.markdown(f"**{len(changes)} mutation(s) fixed** during evolution:")
            st.dataframe(pd.DataFrame(changes), use_container_width=True,
                         hide_index=True)
        else:
            st.info("No mutations improved on the starting sequence this run — "
                    "try a higher mutation rate or more generations.")

    with tab_props:
        props_df = pd.DataFrame({
            "Property": ["Fitness Score", "Instability Index", "GRAVY",
                         "Isoelectric Point", "Molecular Weight (Da)"],
            "Start": [
                result.starting_report.score,
                result.starting_report.instability_index,
                result.starting_report.gravy,
                result.starting_report.isoelectric_point,
                result.starting_report.molecular_weight,
            ],
            "Evolved": [
                result.final_report.score,
                result.final_report.instability_index,
                result.final_report.gravy,
                result.final_report.isoelectric_point,
                result.final_report.molecular_weight,
            ],
        })
        props_df["Change"] = props_df["Evolved"] - props_df["Start"]
        st.dataframe(props_df, use_container_width=True, hide_index=True)
        st.caption(
            "A **lower instability index** is the main driver of higher fitness here "
            "— it is the property most directly tied to a protein staying folded."
        )

    with tab_data:
        st.dataframe(history_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download generation data (CSV)",
            data=history_df.to_csv(index=False).encode("utf-8"),
            file_name="evozyme_evolution.csv",
            mime="text/csv",
        )

else:
    st.info("👆 Set your parameters in the sidebar, then press **Evolve!** to start "
            "the simulation.")


# =================================================================================
# ABOUT THE AUTHOR
# =================================================================================
st.divider()
st.subheader("👩‍🔬 About the Author")
st.markdown(
    """
    **EvoZyme was created by Lyna Saker** — a fresh high-school graduate with a deep
    passion for computational biology, genetics, and protein-engineering research.

    Lyna built this project to share her enthusiasm for this kind of science and to
    make her work openly available for **anyone in the world** to explore, learn from,
    and enjoy. If it sparks your curiosity about how we might one day engineer enzymes
    to fight plastic pollution, then it has done its job. 🌍♻️
    """
)


# =================================================================================
# FOOTER — the honest "how the fitness score works" section
# =================================================================================
st.divider()
with st.expander("🧠 How is 'fitness' calculated? (Read this before defending the project!)"):
    st.markdown(
        r"""
        EvoZyme cannot measure real catalytic activity in a browser, so it uses a
        **simplified, physics-inspired proxy for protein stability**, computed from
        the sequence with **Biopython's ProtParam**. The fitness score (0–100) blends
        three real biochemical properties:

        | Property | Biology | Weight | Reward rule |
        |---|---|---|---|
        | **Instability Index** | Estimates whether the protein stays folded *in vitro*; < 40 = stable | 60% | Lower is better |
        | **GRAVY** (hydropathy) | Average oiliness; drives the hydrophobic core but too much causes aggregation | 25% | Closest to a mild target (−0.2) is best |
        | **Isoelectric Point** | pH of zero net charge; proteins are least soluble *at* their pI | 15% | Reward distance from the working pH (~8) |

        **Honest limitation:** a more stable physicochemical profile *correlates with*
        a more robust industrial enzyme, but it does **not** prove the variant
        actually digests PET faster — that requires wet-lab experiments. EvoZyme
        demonstrates the *algorithm* of Directed Evolution, not a validated
        activity prediction. Being able to state this clearly is the most important
        part of understanding the model.
        """
    )
