"""
evolution.py
============
Core scientific logic for EvoZyme — a Directed Evolution simulator.

This module is deliberately kept SEPARATE from the Streamlit UI (app.py) so that
the science can be read, tested, and defended on its own. Everything here is plain
Python + Biopython, with no UI code.

----------------------------------------------------------------------------------
THE BIOLOGY IN ONE PARAGRAPH
----------------------------------------------------------------------------------
"Directed Evolution" mimics natural selection inside a test tube. We take a gene
(here: the gene for the PETase enzyme), make many slightly mutated copies of it
(this models *error-prone PCR*, a lab technique that intentionally introduces
random copying mistakes), and then we keep only the variants whose protein behaves
"better" by some measurable property. The survivors are copied again, mutated
again, and the cycle repeats. Over many generations the population drifts toward
high-performing variants — exactly the logic of a Genetic Algorithm (GA).

Frances Arnold won the 2018 Nobel Prize in Chemistry for pioneering this approach.

----------------------------------------------------------------------------------
WHAT "FITNESS" MEANS HERE (and the honest caveat)
----------------------------------------------------------------------------------
In a real lab, fitness = how fast the enzyme actually chews up PET plastic, measured
experimentally. We cannot measure that in a browser, so EvoZyme uses a SIMPLIFIED,
PHYSICS-INSPIRED PROXY built from sequence-derived properties (via Biopython's
ProtParam). These properties correlate with protein *stability* — and a more stable
PETase tends to keep working at the higher temperatures used in industrial recycling.

So: we are not predicting catalytic activity. We are rewarding variants whose
physicochemical profile looks more like a stable, well-folded protein. This is a
teaching model, not a drug-discovery engine — and saying that clearly is part of
understanding it.
"""

from __future__ import annotations  # lets us use `int | None` style hints on older Python

import random
from dataclasses import dataclass, field

# Biopython's ProtParam computes standard protein-chemistry descriptors from
# a raw amino-acid sequence — the same quantities a biochemist reads off a datasheet.
from Bio.SeqUtils.ProtParam import ProteinAnalysis


# ---------------------------------------------------------------------------------
# 1. THE ALPHABET OF LIFE
# ---------------------------------------------------------------------------------
# Proteins are chains built from 20 standard amino acids, each written as one letter.
# A mutation, at the protein level, is simply swapping one of these letters for another.
AMINO_ACIDS = list("ACDEFGHIKLMNPQRSTVWY")

# We group amino acids by the chemistry of their side chains. This lets us label a
# mutation as "conservative" (similar chemistry, usually well tolerated) or
# "radical" (different chemistry, more likely to disrupt the fold). Error-prone PCR
# produces both kinds at random — we don't bias the mutation itself, we only *report*
# the chemistry so the user can see what changed.
AA_PROPERTIES = {
    "hydrophobic": set("AVLIMFWC"),  # oily, tend to bury in the protein core
    "polar":       set("STNQGYP"),   # like water, sit on the surface
    "positive":    set("KRH"),       # basic, positively charged at neutral pH
    "negative":    set("DE"),        # acidic, negatively charged at neutral pH
}


def classify_amino_acid(aa: str) -> str:
    """Return the chemical family of a single amino acid (for educational display)."""
    for family, members in AA_PROPERTIES.items():
        if aa in members:
            return family
    return "unknown"


# ---------------------------------------------------------------------------------
# 2. A DEFAULT STARTING SEQUENCE (a simplified PETase fragment)
# ---------------------------------------------------------------------------------
# This is a short, illustrative fragment loosely representative of the *Ideonella
# sakaiensis* PETase active-site region. It is intentionally simplified so the
# simulation runs in seconds in a browser. Real PETase is ~290 amino acids long.
DEFAULT_PETASE_FRAGMENT = (
    "MNFPRASRLMQAAVLGGLMAVSAAATAQTNPYARGPNPTAASLEASAGPFTVRSFTVSRPSG"
)


# ---------------------------------------------------------------------------------
# 3. THE FITNESS FUNCTION  (the scientific heart of the project)
# ---------------------------------------------------------------------------------
@dataclass
class FitnessReport:
    """A transparent record of *why* a variant scored what it did.

    Keeping the components separate (rather than just a single number) means you can
    explain in an interview exactly which biochemical property drove the score.
    """
    score: float
    instability_index: float
    gravy: float
    isoelectric_point: float
    molecular_weight: float


def calculate_fitness(sequence: str) -> FitnessReport:
    """Score a protein sequence on a simplified 'stability' proxy (0–100, higher = fitter).

    We combine THREE sequence-derived properties from Biopython's ProtParam. Each is
    a real, textbook protein descriptor; we explain the biology of each below.

    NOTE: an invalid/empty sequence returns score 0 so the GA can safely discard it.
    """
    # ProteinAnalysis only accepts the 20 standard letters. Guard against junk input.
    if not sequence or any(aa not in AMINO_ACIDS for aa in sequence):
        return FitnessReport(0.0, 0.0, 0.0, 0.0, 0.0)

    analysis = ProteinAnalysis(sequence)

    # --- Property A: Instability Index -------------------------------------------
    # Guruprasad's instability index estimates how stable the protein is *in a test
    # tube*. It is computed from the frequencies of specific neighbouring amino-acid
    # pairs (dipeptides) that are statistically over-represented in short-lived
    # proteins. RULE OF THUMB: index < 40 => predicted STABLE; > 40 => UNSTABLE.
    # Because lower is better, we INVERT it to turn it into a reward.
    instability = analysis.instability_index()

    # --- Property B: GRAVY (Grand Average of Hydropathy) -------------------------
    # The average "oiliness" of all residues (Kyte–Doolittle scale). The hydrophobic
    # core is the glue that holds a folded protein together, so a modestly positive
    # GRAVY can signal a well-packed core. But TOO hydrophobic and the protein
    # aggregates/precipitates instead of folding. So the ideal is a sweet spot, not
    # "as high as possible" — we reward proximity to a target, not the raw value.
    gravy = analysis.gravy()

    # --- Property C: Isoelectric Point (pI) --------------------------------------
    # The pH at which the protein carries no net charge. At a pH equal to its pI a
    # protein is least soluble (charges no longer repel neighbours, so molecules clump
    # together). Industrial PET hydrolysis runs in a mildly basic buffer (~pH 8), so
    # we *reward* variants whose pI sits comfortably away from 8 — keeping the enzyme
    # soluble and dispersed in its working environment.
    isoelectric = analysis.isoelectric_point()

    # Molecular weight is reported for context/education; it does not drive the score.
    mol_weight = analysis.molecular_weight()

    # --- Combine the properties into one fitness score ---------------------------
    # Each property is mapped to a 0..1 "sub-score", then weighted. The weights encode
    # a biological opinion: stability matters most, then core packing, then solubility.

    # A) Stability sub-score: full marks at index <= 0, zero marks at index 80+.
    #    (The instability index can even go slightly negative for very stable
    #    proteins, so we clamp to 1.0 to keep the final score within 0–100.)
    stability_score = min(1.0, max(0.0, 1.0 - (instability / 80.0)))

    # B) Core-packing sub-score: a Gaussian bump peaking at a mildly hydrophobic
    #    target of -0.2 (typical for soluble globular proteins). Distance in either
    #    direction is penalised — too oily aggregates, too watery won't pack a core.
    gravy_target = -0.2
    gravy_score = 2.718281828 ** (-((gravy - gravy_target) ** 2) / 0.5)

    # C) Solubility sub-score: reward distance of the pI from the working pH (~8).
    #    Capped so being far away gives full marks rather than runaway credit.
    working_ph = 8.0
    solubility_score = min(1.0, abs(isoelectric - working_ph) / 4.0)

    # Weighted blend -> scale to a friendly 0–100 range.
    score = 100.0 * (
        0.60 * stability_score +
        0.25 * gravy_score +
        0.15 * solubility_score
    )

    return FitnessReport(
        score=round(score, 3),
        instability_index=round(instability, 2),
        gravy=round(gravy, 3),
        isoelectric_point=round(isoelectric, 2),
        molecular_weight=round(mol_weight, 1),
    )


# ---------------------------------------------------------------------------------
# 4. MUTATION  (models error-prone PCR)
# ---------------------------------------------------------------------------------
def mutate(sequence: str, mutation_rate: float, rng: random.Random) -> str:
    """Return a mutated copy of `sequence`.

    Each residue is independently swapped for a random different amino acid with
    probability `mutation_rate`. This is the protein-level signature of error-prone
    PCR: random point mutations scattered along the gene. A higher rate explores more
    of "sequence space" but risks destroying good variants — the classic
    exploration/exploitation trade-off.
    """
    residues = list(sequence)
    for i, aa in enumerate(residues):
        if rng.random() < mutation_rate:
            # Pick a *different* amino acid so the mutation is always a real change.
            choices = [x for x in AMINO_ACIDS if x != aa]
            residues[i] = rng.choice(choices)
    return "".join(residues)


# ---------------------------------------------------------------------------------
# 5. SELECTION + BREEDING  (one full generation)
# ---------------------------------------------------------------------------------
@dataclass
class GenerationResult:
    """Snapshot of the population at the end of one generation."""
    generation: int
    best_score: float
    average_score: float
    best_sequence: str
    best_report: FitnessReport


@dataclass
class EvolutionRun:
    """The complete history of a simulation, ready to plot or report on."""
    history: list = field(default_factory=list)   # list[GenerationResult]
    starting_sequence: str = ""
    starting_report: FitnessReport = None
    final_sequence: str = ""
    final_report: FitnessReport = None


def run_evolution(
    starting_sequence: str,
    generations: int = 50,
    population_size: int = 100,
    mutation_rate: float = 0.05,
    survival_fraction: float = 0.10,
    seed: int | None = None,
    progress_callback=None,
) -> EvolutionRun:
    """Run the full Directed Evolution loop and return its complete history.

    Parameters
    ----------
    starting_sequence : str   The baseline ("wild-type") enzyme to improve.
    generations       : int   How many rounds of mutate->score->select to run.
    population_size   : int   How many variants live in each generation.
    mutation_rate     : float Per-residue probability of a mutation (0–1).
    survival_fraction : float Top fraction that survives selection (e.g. 0.10 = top 10%).
    seed              : int    Fix the random seed for reproducible runs (good science!).
    progress_callback : func   Optional fn(gen_index, total) for UI progress bars.

    Returns
    -------
    EvolutionRun with a per-generation history of best/average fitness.
    """
    # A dedicated RNG (seeded if requested) keeps runs reproducible — a reviewer can
    # rerun your experiment and get the same curve, which is what real science demands.
    rng = random.Random(seed)

    starting_sequence = starting_sequence.strip().upper()
    start_report = calculate_fitness(starting_sequence)

    # ---- Generation 0: seed the population by mutating the wild-type --------------
    # We start everyone as a slightly-varied copy of the input enzyme, so generation 1
    # already contains diversity for selection to act on.
    population = [
        mutate(starting_sequence, mutation_rate, rng)
        for _ in range(population_size)
    ]

    run = EvolutionRun(
        starting_sequence=starting_sequence,
        starting_report=start_report,
    )

    # Number of survivors per generation (at least 2, so there is something to breed).
    n_survivors = max(2, int(population_size * survival_fraction))

    for gen in range(1, generations + 1):
        # --- SCORE: evaluate every variant's fitness ----------------------------
        scored = [(seq, calculate_fitness(seq)) for seq in population]

        # --- SELECT: rank by fitness, keep the elite ("survival of the fittest") --
        scored.sort(key=lambda pair: pair[1].score, reverse=True)
        survivors = scored[:n_survivors]

        best_seq, best_report = survivors[0]
        avg_score = sum(rep.score for _, rep in scored) / len(scored)

        run.history.append(GenerationResult(
            generation=gen,
            best_score=best_report.score,
            average_score=round(avg_score, 3),
            best_sequence=best_seq,
            best_report=best_report,
        ))

        if progress_callback:
            progress_callback(gen, generations)

        # --- BREED the next generation ------------------------------------------
        # ELITISM: copy the single best variant in UNCHANGED. This guarantees the
        # population can never get *worse* than its best-so-far — the fitness curve
        # only climbs or plateaus, never crashes.
        next_population = [best_seq]

        # Fill the rest of the new population from the survivor gene pool. Each new
        # variant is a mutated copy of a randomly chosen survivor, modelling another
        # round of error-prone PCR on the winners.
        survivor_seqs = [seq for seq, _ in survivors]
        while len(next_population) < population_size:
            parent = rng.choice(survivor_seqs)
            next_population.append(mutate(parent, mutation_rate, rng))

        population = next_population

    # Record the final champion of the last generation.
    if run.history:
        run.final_sequence = run.history[-1].best_sequence
        run.final_report = run.history[-1].best_report

    return run


# ---------------------------------------------------------------------------------
# 6. A tiny self-test so you can run `python evolution.py` and see it work.
# ---------------------------------------------------------------------------------
if __name__ == "__main__":
    print("Running a quick EvoZyme self-test...\n")
    result = run_evolution(
        DEFAULT_PETASE_FRAGMENT,
        generations=30,
        population_size=80,
        mutation_rate=0.04,
        seed=42,
    )
    print(f"Start fitness : {result.starting_report.score}")
    print(f"Final fitness : {result.final_report.score}")
    print(f"Improvement   : {result.final_report.score - result.starting_report.score:+.2f} points")
    print(f"\nStart sequence: {result.starting_sequence}")
    print(f"Final sequence: {result.final_sequence}")
