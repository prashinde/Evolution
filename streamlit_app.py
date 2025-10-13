import streamlit as st
import numpy as np
import plotly.graph_objects as go
from evolution import run_gene_sim_realistic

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

def build_plotly_animation(history: np.ndarray) -> go.Figure:
    """Return an animated Plotly figure showing type proportions over time."""
    if history.size == 0:
        return go.Figure()

    generations = np.arange(history.shape[0])
    type_labels = [
        ("Type A (male)", "#636EFA"),
        ("Type B (female)", "#EF553B"),
        ("Type C (mixed)", "#00CC96"),
    ]

    # Initial traces (first frame) keep legends visible.
    initial_traces = [
        go.Scatter(
            x=generations[:1],
            y=history[:1, idx],
            mode="lines",
            name=label,
            line=dict(width=3, color=color),
        )
        for idx, (label, color) in enumerate(type_labels)
    ]
    fig = go.Figure(data=initial_traces)

    frames = []
    for gen in range(history.shape[0]):
        frame_data = [
            go.Scatter(
                x=generations[: gen + 1],
                y=history[: gen + 1, idx],
                mode="lines",
                name=label,
                line=dict(width=3, color=color),
                showlegend=False,
            )
            for idx, (label, color) in enumerate(type_labels)
        ]
        frames.append(go.Frame(data=frame_data, name=str(gen)))

    slider_steps = [
        {
            "method": "animate",
            "args": [[str(gen)], {"mode": "immediate", "frame": {"duration": 0, "redraw": True}, "transition": {"duration": 0}}],
            "label": str(gen),
        }
        for gen in range(history.shape[0])
    ]

    fig.frames = frames
    max_generation = int(generations[-1]) if generations.size else 0
    x_range = [0, max(1, max_generation)]
    fig.update_layout(
        title="Gene-type evolution (animated)",
        xaxis=dict(title="Generation", range=x_range, fixedrange=False),
        yaxis=dict(title="Proportion in population", range=[0, 1], fixedrange=True),
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        updatemenus=[
            {
                "type": "buttons",
                "showactive": False,
                "buttons": [
                    {
                        "label": "Play",
                        "method": "animate",
                        "args": [None, {"frame": {"duration": 100, "redraw": True}, "fromcurrent": True, "transition": {"duration": 0}}],
                    },
                    {
                        "label": "Pause",
                        "method": "animate",
                        "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}],
                    },
                ],
            }
        ],
        sliders=[
            {
                "active": 0,
                "steps": slider_steps,
                "transition": {"duration": 0},
                "x": 0.1,
                "len": 0.8,
                "currentvalue": {"prefix": "Generation: "},
            }
        ],
    )
    return fig

if run_button:
    with st.spinner("Running simulation..."):
        try:
            res = cached_run(params)
        except Exception as e:
            st.error(f"Simulation failed: {e}")
            raise

    # Animated Plotly chart
    fig = build_plotly_animation(res)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    st.subheader("Final proportions")
    st.write({"A (male)": float(res[-1,0]), "B (female)": float(res[-1,1]), "C (mixed)": float(res[-1,2])})

    # No deaths tracked in the compete-only model

else:
    st.info("Adjust sliders and press 'Run simulation' to execute.")
    st.write("Current (normalized) initial fractions:", init.tolist())
