"""
Evolution simulation (aggregate, fixed-N, monthly step, no aging)

Algorithm overview (high level):

Goal
- Track proportions of three gene-types over generations (A=male-only, B=female-only, C=mixed).
- Reproduction is modeled via aggregate gamete pools, not explicit pairs.
- Population size is kept constant (N) each generation for stability and comparability.

Key entities
- Types: A (produces only sperm), B (produces only eggs), C (produces both but at a fractional rate).
- No aging or cohorts; we track only totals per type (A/B/C).

Per-generation algorithm
1) Compute current totals and proportions (nA, nB, nC) by summing across age cohorts.
2) Compute active (not-in-cooldown) fractions for B and C egg producers.
3) Determine mixed-role behavior for C using population proportions and a C×C pairing propensity:
   - prob_C_male   = pB + c_self_mate_prop * pC   (C acts male vs B or in C×C encounters)
   - prob_C_female = pA + c_self_mate_prop * pC   (C acts female vs A or in C×C encounters)
   Note: This models C meeting another C (two distinct individuals), not selfing.
4) Compute effective gamete supply per type (using the current mixed_fractional_t based on decay settings):
   - sperm_A = sperm_per_male * sperm_viability
   - sperm_C = sperm_per_male * mixed_fractional_t * sperm_viability
   - eggs_B  = eggs_per_female
   - eggs_C  = eggs_per_female * mixed_fractional_t
5) Aggregate gametes available this generation:
   - total_eggs  = nB * active_B_frac * eggs_B + nC * active_C_frac * prob_C_female * eggs_C
   - total_sperm = nA * sperm_A + nC * prob_C_male * sperm_C
6) Births are limited by the bottleneck: offspring = floor(min(total_eggs, total_sperm)).
7) Assign parents statistically (mass action):
   - father_weights = [A: nA*sperm_A, B: 0, C: nC*prob_C_male*sperm_C]
   - mother_weights = [A: 0, B: nB*active_B_frac*eggs_B, C: nC*active_C_frac*prob_C_female*eggs_C]
   Normalize to probabilities and sample fathers and mothers for each offspring.
8) Child type inheritance: each child inherits the type of either mother or father with 50% probability.
   Count child types (child_counts) and convert to proportions.
9) Fixed-N update: sample newborn cohort of total size N from child type proportions (Multinomial).
10) Record normalized proportions (A,B,C) in the history array.

Notes/assumptions
- No explicit mortality is tracked; oldest cohorts are implicitly replaced due to fixed-N births.
- Only egg producers observe nurture cooldown; sperm production has no cooldown.
- C×C propensity controls how often two C split roles; self-mating is not modeled.

Outputs
- history: ndarray (generations x 3) with proportions of A, B, C for each generation.
"""

import numpy as np
import matplotlib.pyplot as plt

def run_gene_sim_realistic(
    N=10000,
    generations=500,
    # Human-like monthly step: ~200M sperm per ejaculate, with heavy attrition
    sperm_per_male=200_000_000,
    sperm_viability=0.005,   # ~0.5% effective viability to reach/penetrate
    eggs_per_female=1,       # ~1 ovulation per month
    mixed_fractional=0.99,
    mixed_fractional_decay_interval=None,
    mixed_fractional_decay_amount=0.0,
    mixed_fractional_min=0.0,
    nurture_period=10,        # ~9–12 months cooldown
    init_fraction=(0.33, 0.33, 0.34),
    seed=42,
    # Fraction of C encounters with C that result in one acting male and the other female.
    # 0.5 matches previous approximation; 1.0 means all C×C pairings split roles.
    c_self_mate_prop=0.5
):
    # Deterministic seeding for repeatability (UI can vary seed)
    np.random.seed(seed)

    # Effective gamete counts per individual (C depends on per-generation decay).
    # A produces sperm only; C produces both at a fractional rate.
    sperm_A = sperm_per_male * sperm_viability
    eggs_B = eggs_per_female

    base_mixed_fractional = float(mixed_fractional)
    decay_interval = (
        int(mixed_fractional_decay_interval)
        if mixed_fractional_decay_interval and mixed_fractional_decay_interval > 0
        else None
    )
    decay_amount = float(mixed_fractional_decay_amount)
    mixed_floor = max(0.0, float(mixed_fractional_min))

    def current_mixed_fractional(generation: int) -> float:
        if decay_interval is None or decay_amount <= 0:
            return base_mixed_fractional
        steps = generation // decay_interval
        return max(base_mixed_fractional - steps * decay_amount, mixed_floor)

    # Initialize totals (no aging/cohorts)
    totals = np.array([
        int(N*init_fraction[0]),
        int(N*init_fraction[1]),
        int(N*init_fraction[2])
    ], dtype=int)
    totals[0] += N - totals.sum()  # rounding fix to ensure sum=N

    history = []

    for gen in range(generations):
        # Current totals per type (no ages)
        nA, nB, nC = totals
        total = nA + nB + nC
        pA, pB, pC = nA/total, nB/total, nC/total

        # No cooldown/aging: everyone available according to role
        active_B_frac = 1.0
        active_C_frac = 1.0

        # Mixed acting probabilities with explicit C×C pairing control.
        # "c_self_mate_prop * pC" approximates the share of C engaged in C×C pairings that split roles
        # (two distinct C individuals; no self-self mating).
        prob_C_male = pB + c_self_mate_prop * pC
        prob_C_female = pA + c_self_mate_prop * pC

        mixed_frac_now = current_mixed_fractional(gen)
        sperm_C = sperm_per_male * mixed_frac_now * sperm_viability
        eggs_C = eggs_per_female * mixed_frac_now

        # Aggregate gamete supply (egg side reduced by cooldown availability)
        total_eggs = nB * active_B_frac * eggs_B + nC * active_C_frac * prob_C_female * eggs_C
        total_sperm = nA * sperm_A + nC * prob_C_male * sperm_C

        offspring = int(min(total_eggs, total_sperm))
        if offspring <= 0:
            history.append((pA, pB, pC))
            # still age cooldowns and age population with zero newborns
            next_totals = np.array([0, 0, 0], dtype=int)
        else:
            # Sperm contributors: A, B, C (total males/females across ages)
            father_weights = np.array([nA*sperm_A, 0, nC*prob_C_male*sperm_C])
            father_probs = father_weights / father_weights.sum()

            # Egg contributors: A, B, C
            mother_weights = np.array([0, nB*active_B_frac*eggs_B, nC*active_C_frac*prob_C_female*eggs_C])
            mother_probs = mother_weights / mother_weights.sum()

            # Sample parents statistically by contribution weight
            fathers = np.random.choice([0,1,2], size=offspring, p=father_probs)
            mothers = np.random.choice([0,1,2], size=offspring, p=mother_probs)
            inherit_from_mom = np.random.rand(offspring) < 0.5
            children = np.where(inherit_from_mom, mothers, fathers)
            child_counts = np.bincount(children, minlength=3)
            probs = child_counts / child_counts.sum()
            # Keep total population size fixed at N via multinomial sampling of newborns
            next_totals = np.random.multinomial(N, probs)

        # Update totals directly
        totals = next_totals

        # Record proportions
        history.append(tuple(totals / totals.sum()))

    history = np.array(history)
    # Return only history; no deaths tracked in the compete-only fixed-N model
    return history


def plot_history(history, figsize=(10, 4)):
    """Return a matplotlib Figure plotting the history array (generations x 3).

    This helper does NOT call plt.show so it is safe to use from web UIs.
    """
    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(history[:, 0], label="Type A (male)")
    ax.plot(history[:, 1], label="Type B (female)")
    ax.plot(history[:, 2], label="Type C (mixed)")
    ax.set_xlabel("Generation")
    ax.set_ylabel("Proportion in population")
    ax.set_title("Gene-type Evolution with Nurturing Delay")
    ax.legend()
    ax.grid(True)
    return fig

if __name__ == "__main__":
    # Run simulation with default demo parameters when executed as a script
    params = {
        "N": 10000,
        "generations": 400,
        "sperm_viability": 0.0005,
        "nurture_period": 3
    }

    res = run_gene_sim_realistic(**params)

    # Plot results
    plt.figure(figsize=(10,5))
    plt.plot(res[:,0], label="Type A (male)")
    plt.plot(res[:,1], label="Type B (female)")
    plt.plot(res[:,2], label="Type C (mixed)")
    plt.xlabel("Generation")
    plt.ylabel("Proportion in population")
    plt.title("Gene-type Evolution with Nurturing Delay")
    plt.legend()
    plt.grid(True)
    plt.show()

    print("Final proportions:")
    print(f"A (male):   {res[-1,0]:.3f}")
    print(f"B (female): {res[-1,1]:.3f}")
    print(f"C (mixed):  {res[-1,2]:.3f}")
