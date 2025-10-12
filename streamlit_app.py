import streamlit as st
import numpy as np
from evolution import run_gene_sim_realistic, plot_history

st.set_page_config(page_title="Evolution Simulator", layout="wide")

st.title("Evolution Simulator — Interactive")
st.markdown("Monthly time step, human-like defaults. Adjust sliders to explore.")

with st.sidebar:
    st.header("Simulation parameters")
    N = st.slider(
        "Population size (N)",
        min_value=100,
        max_value=200000,
        value=10000,
        step=100,
        help="Total number of individuals kept in the population each generation."
    )
    generations = st.slider(
        "Generations",
        min_value=1,
        max_value=2000,
        value=400,
        step=1,
        help="How many simulation steps (generations) to run before reporting results."
    )
    sperm_per_male = st.slider(
        "Sperm per male per step (~ejaculate)",
        min_value=0,
        max_value=500_000_000,
        value=200_000_000,
        step=1_000_000,
        help="Viable sperm produced by each A individual or male-acting C per generation."
    )
    sperm_viability = st.slider(
        "Sperm viability (fraction reaching egg)",
        min_value=0.0,
        max_value=0.05,
        value=0.005,
        step=0.0005,
        format="%.6f",
        help="Fraction of sperm that survive to reach eggs; scales effective sperm supply."
    )
    eggs_per_female = st.slider(
        "Eggs per female per step",
        min_value=0,
        max_value=10,
        value=1,
        step=1,
        help="Eggs produced by each B individual or female-acting C each generation."
    )
    mixed_fractional = st.slider(
        "Mixed fractional start (C mixing)",
        min_value=0.0,
        max_value=1.0,
        value=0.99,
        step=0.01,
        format="%.2f",
        help="Initial fertility multiplier applied when type C individuals act as male or female."
    )
    mixed_fractional_decay_interval = st.slider(
        "Mixed fractional decay interval (generations, 0=none)",
        min_value=0,
        max_value=500,
        value=15,
        step=1,
        help="Number of generations between reductions in mixed-type fertility (set 0 to disable decay)."
    )
    mixed_fractional_decay_amount = st.slider(
        "Mixed fractional decay per interval",
        min_value=0.0,
        max_value=0.2,
        value=0.01,
        step=0.01,
        format="%.2f",
        help="How much to subtract from mixed-type fertility every decay interval."
    )
    mixed_fractional_min = st.slider(
        "Mixed fractional floor",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.01,
        format="%.2f",
        help="Minimum fertility multiplier C individuals can reach after repeated decay steps."
    )
    nurture_period = st.slider(
        "Nurture (cooldown) period (months)",
        min_value=0,
        max_value=24,
        value=10,
        step=1,
        help="Intended cooldown between births for egg producers (reserved for future use in this model)."
    )
    c_self_mate_prop = st.slider(
        "C×C pairing propensity",
        min_value=0.0,
        max_value=1.0,
        value=0.5,
        step=0.05,
        format="%.2f",
        help="Share of C×C encounters that split into male and female roles, enabling reproduction."
    )
    seed = st.slider(
        "Random seed",
        min_value=0,
        max_value=99999,
        value=42,
        step=1,
        help="Seed for NumPy’s RNG to keep runs reproducible with identical parameters."
    )

    st.markdown("---")
    st.header("Aging (no mortality)")

    st.markdown("---")
    st.header("Initial fractions (A, B, C)")
    init_A = st.slider(
        "Init fraction A",
        min_value=0.0,
        max_value=1.0,
        value=0.33,
        step=0.01,
        format="%.2f",
        help="Starting share of type A (male-only) individuals before normalization."
    )
    init_B = st.slider(
        "Init fraction B",
        min_value=0.0,
        max_value=1.0,
        value=0.33,
        step=0.01,
        format="%.2f",
        help="Starting share of type B (female-only) individuals before normalization."
    )
    init_C = st.slider(
        "Init fraction C",
        min_value=0.0,
        max_value=1.0,
        value=0.34,
        step=0.01,
        format="%.2f",
        help="Starting share of type C (mixed-role) individuals before normalization."
    )

    st.markdown("(fractions will be normalized to sum to 1)")

    run_button = st.button("Run simulation")

# Normalize init fractions so they sum to 1
init = np.array([init_A, init_B, init_C], dtype=float)
if init.sum() <= 0:
    init = np.array([0.33,0.33,0.34])
else:
    init = init / init.sum()

params = dict(
    N=int(N),
    generations=int(generations),
    sperm_per_male=int(sperm_per_male),
    sperm_viability=float(sperm_viability),
    eggs_per_female=int(eggs_per_female),
    mixed_fractional=float(mixed_fractional),
    mixed_fractional_decay_interval=int(mixed_fractional_decay_interval) if mixed_fractional_decay_interval else None,
    mixed_fractional_decay_amount=float(mixed_fractional_decay_amount),
    mixed_fractional_min=float(mixed_fractional_min),
    nurture_period=int(nurture_period),
    init_fraction=tuple(init.tolist()),
    seed=int(seed)
)
params["c_self_mate_prop"] = float(c_self_mate_prop)

st.sidebar.markdown("---")
st.sidebar.write(params)

@st.cache_data
def cached_run(params):
    return run_gene_sim_realistic(**params)

if run_button:
    with st.spinner("Running simulation..."):
        try:
            res = cached_run(params)
        except Exception as e:
            st.error(f"Simulation failed: {e}")
            raise

    # Plot using the module helper (returns a Figure)
    fig = plot_history(res, figsize=(10, 4))
    st.pyplot(fig)

    st.subheader("Final proportions")
    st.write({"A (male)": float(res[-1,0]), "B (female)": float(res[-1,1]), "C (mixed)": float(res[-1,2])})

    # No deaths tracked in the compete-only model

else:
    st.info("Adjust sliders and press 'Run simulation' to execute.")
    st.write("Current (normalized) initial fractions:", init.tolist())
