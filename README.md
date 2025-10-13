# Evolution Simulator Web UI

This adds a Streamlit-based web UI to interactively run the simulation in `evolution.py`, complete with an animated Plotly chart that plays through the population mix over time.

![Example](assets/streamlit_ui.png)

Quick start:

```
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

The Streamlit app exposes every model parameter as a sidebar slider with tooltips describing the effect of each control. Once you press **Run simulation**, the results animate generation by generation; use the built-in play/pause controls to explore the trajectory or scrub to a specific generation.

All parameters from `evolution.py` are exposed as sliders in the sidebar. The initial fractions A/B/C are provided as three sliders and will be normalized to sum to 1 before running the simulation.

Notes:

- Large population sizes and high generation counts may take time to compute. Use smaller values for fast iteration.
- The app caches runs for identical parameter sets.
- Mixed-type fertility can now decay over time: set the starting value, decay interval, decrement amount, and floor to model gradual changes in C-role effectiveness.

Population and aging

- The model keeps total population fixed at `N` each generation by sampling newborns to size `N`.
- There is no explicit mortality; cohorts age through a fixed `lifespan`, and the oldest cohort is implicitly replaced by the newborn cohort each generation.

Model notes:

- Types: A (male-only), B (female-only), C (mixed).
- Mixed behavior: C acts as male when encountering female, and as female when encountering male. C×C pairings are supported via `C×C pairing propensity` (0.0–1.0). This parameter controls the share of C×C encounters that split roles (one acts male, one acts female). No individual mates with itself.
- Reproduction: births per generation are limited by min(total viable sperm, total eggs). Offspring inherit either parent type with 50% probability.
- Mixed fractional fertility: type C starts at the configured `mixed fractional start` multiplier and can drop by `mixed fractional decay per interval` every `mixed fractional decay interval` generations until it reaches the configured floor.

Human-like defaults

- Time step ~ 1 month.
- Sperm per male per step ≈ 200M; effective viability slider defaults to ~0.5% (heavy in vivo attrition).
- Eggs per female per step = 1.
- Nurture (cooldown) ≈ 10 months by default (gestation + spacing).

Screenshot above: Streamlit UI with human-like monthly parameters and live proportion plot.
