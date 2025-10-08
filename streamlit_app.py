import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
from evolution import run_gene_sim_realistic, plot_history

st.set_page_config(page_title="Evolution Simulator", layout="wide")

st.title("Evolution Simulator — Interactive")
st.markdown("Adjust parameters with the sliders in the sidebar and the simulation will update.")

with st.sidebar:
    st.header("Simulation parameters")
    N = st.slider("Population size (N)", min_value=100, max_value=200000, value=10000, step=100)
    generations = st.slider("Generations", min_value=1, max_value=2000, value=400, step=1)
    sperm_per_male = st.slider("Sperm per male", min_value=0, max_value=2_000_000, value=1_000_000, step=1000)
    sperm_viability = st.slider("Sperm viability (fraction)", min_value=0.0, max_value=0.01, value=0.0005, step=0.0001, format="%.6f")
    eggs_per_female = st.slider("Eggs per female", min_value=0, max_value=1000, value=10, step=1)
    mixed_fractional = st.slider("Mixed fractional (C mixing) ", min_value=0.0, max_value=1.0, value=0.5, step=0.01, format="%.2f")
    nurture_period = st.slider("Nurture (cooldown) period (generations)", min_value=0, max_value=20, value=3, step=1)
    lifespan = st.slider("Lifespan (generations/cohorts)", min_value=1, max_value=20, value=6, step=1)
    seed = st.slider("Random seed", min_value=0, max_value=99999, value=42, step=1)

    st.markdown("---")
    st.header("Age-based mortality")
    age_death_threshold = st.slider("Age death threshold (age > threshold subject to mortality)", min_value=0, max_value=19, value=2, step=1)
    age_death_rate = st.slider("Age death rate (fraction dying each gen when older than threshold)", min_value=0.0, max_value=1.0, value=0.95, step=0.01, format="%.2f")

    st.markdown("---")
    st.header("Initial fractions (A, B, C)")
    init_A = st.slider("Init fraction A", min_value=0.0, max_value=1.0, value=0.33, step=0.01, format="%.2f")
    init_B = st.slider("Init fraction B", min_value=0.0, max_value=1.0, value=0.33, step=0.01, format="%.2f")
    init_C = st.slider("Init fraction C", min_value=0.0, max_value=1.0, value=0.34, step=0.01, format="%.2f")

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
    nurture_period=int(nurture_period),
    init_fraction=tuple(init.tolist()),
    lifespan=int(lifespan),
    age_death_threshold=int(age_death_threshold),
    age_death_rate=float(age_death_rate),
    seed=int(seed)
)

st.sidebar.markdown("---")
st.sidebar.write(params)

@st.cache_data
def cached_run(params):
    return run_gene_sim_realistic(**params)

if run_button:
    with st.spinner("Running simulation..."):
        try:
            res, deaths = cached_run(params)
        except Exception as e:
            st.error(f"Simulation failed: {e}")
            raise

    # Plot using the module helper (returns a Figure)
    fig = plot_history(res, figsize=(10, 4))
    st.pyplot(fig)

    st.subheader("Final proportions")
    st.write({"A (male)": float(res[-1,0]), "B (female)": float(res[-1,1]), "C (mixed)": float(res[-1,2])})

    # Show deaths per generation
    st.subheader("Deaths per generation")
    st.write({"total_deaths": int(deaths.sum()), "per_generation": deaths.tolist()})
    # small bar chart
    st.bar_chart(deaths)

else:
    st.info("Adjust sliders and press 'Run simulation' to execute.")
    st.write("Current (normalized) initial fractions:", init.tolist())
