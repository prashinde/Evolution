import numpy as np
import matplotlib.pyplot as plt

def run_gene_sim_realistic(
    N=10000,
    generations=500,
    sperm_per_male=1_000_000,
    sperm_viability=0.0005,   # 0.05% viable (more realistic)
    eggs_per_female=10,
    mixed_fractional=0.5,
    nurture_period=3,         # how many generations females rest after conception
    init_fraction=(0.33, 0.33, 0.34),
    # Age / mortality options
    lifespan=6,
    age_death_threshold=2,    # cohorts older than this (age > threshold) subject to mortality
    age_death_rate=0.95,      # fraction that die each generation when older than threshold
    seed=42
):
    np.random.seed(seed)

    # Effective gamete counts
    sperm_A = sperm_per_male * sperm_viability
    sperm_C = sperm_per_male * mixed_fractional * sperm_viability
    eggs_B = eggs_per_female
    eggs_C = eggs_per_female * mixed_fractional

    # Initialize age-structured population: shape (lifespan, 3)
    # Age 0 = newborns, age 1 = one generation old, ..., age lifespan-1 = oldest
    counts_by_age = np.zeros((lifespan, 3), dtype=int)
    init_counts = np.array([int(N*init_fraction[0]), int(N*init_fraction[1]), int(N*init_fraction[2])])
    init_counts[0] += N - init_counts.sum()
    counts_by_age[0, :] = init_counts

    # Cooldown trackers for females of type B and C (per-individual). We'll keep arrays
    # that we resize each generation to match the current number of females, preserving
    # existing cooldown values as much as possible.
    cooldown_B = np.zeros(init_counts[1])
    cooldown_C = np.zeros(init_counts[2])

    history = []
    deaths = []

    for gen in range(generations):
        # Apply age-based mortality: cohorts older than age_death_threshold lose a fraction
        # We apply stochastic deaths via binomial sampling for realism.
        mortality_deaths = np.zeros(3, dtype=int)
        for age in range(age_death_threshold + 1, lifespan):
            if counts_by_age[age].sum() > 0 and age_death_rate > 0:
                # per-type deaths for this age
                d = np.random.binomial(counts_by_age[age], age_death_rate)
                mortality_deaths += d
                counts_by_age[age] = counts_by_age[age] - d

        # Current totals per type (sum across ages)
        nA, nB, nC = counts_by_age.sum(axis=0)
        total = nA + nB + nC
        pA, pB, pC = nA/total, nB/total, nC/total

        # fraction of B and C available for mating (not in cooldown)
        active_B_frac = 1 - (np.mean(cooldown_B > 0) if len(cooldown_B) else 0)
        active_C_frac = 1 - (np.mean(cooldown_C > 0) if len(cooldown_C) else 0)

        # Mixed acting probabilities
        prob_C_male = pB + 0.5*pC
        prob_C_female = pA + 0.5*pC

        # Gamete supply, only active individuals contribute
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

            fathers = np.random.choice([0,1,2], size=offspring, p=father_probs)
            mothers = np.random.choice([0,1,2], size=offspring, p=mother_probs)
            inherit_from_mom = np.random.rand(offspring) < 0.5
            children = np.where(inherit_from_mom, mothers, fathers)
            child_counts = np.bincount(children, minlength=3)
            probs = child_counts / child_counts.sum()
            # total counts for next generation (summed over ages) - keep population size N
            next_totals = np.random.multinomial(N, probs)

        # Regular deaths due to aging out: those in the oldest age cohort die when we shift
        dying_oldest = int(counts_by_age[-1, :].sum())

        # Total deaths this generation = aging deaths + mortality deaths
        total_deaths = dying_oldest + int(mortality_deaths.sum())
        deaths.append(total_deaths)

        # Age the population: shift older ages up, newborns occupy age 0
        counts_by_age[1:] = counts_by_age[:-1]
        counts_by_age[0, :] = next_totals

        # Update cooldowns: decrease timers and resize arrays to match current female counts
        def dec_and_resize(arr, new_len):
            # decrement existing timers
            if len(arr):
                arr = np.maximum(arr - 1, 0)
            # resize preserving leading elements
            if new_len == 0:
                return np.zeros(0)
            if len(arr) >= new_len:
                return arr[:new_len]
            else:
                # pad with zeros for newly created individuals
                return np.concatenate([arr, np.zeros(new_len - len(arr))])

        cooldown_B = dec_and_resize(cooldown_B, int(nB))
        cooldown_C = dec_and_resize(cooldown_C, int(nC))

        # females that conceived go into cooldown (approx half of active females)
        conceived_B = int(nB * active_B_frac * 0.5)
        conceived_C = int(nC * active_C_frac * prob_C_female * 0.5)
        if len(cooldown_B):
            cooldown_B[:conceived_B] = nurture_period
        if len(cooldown_C):
            cooldown_C[:conceived_C] = nurture_period

        # Record proportions (using totals across ages)
        totals = counts_by_age.sum(axis=0)
        history.append(tuple(totals / totals.sum()))

    history = np.array(history)
    deaths = np.array(deaths)
    # Maintain backward compatibility: return just history by default
    return (history, deaths)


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

