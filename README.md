# Evolution Simulator Web UI

This adds a Streamlit-based web UI to interactively run the simulation in `evolution.py`.

How to run:

```
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

All parameters from `evolution.py` are exposed as sliders in the sidebar. The initial fractions A/B/C are provided as three sliders and will be normalized to sum to 1 before running the simulation.

Notes:

- Large population sizes and high generation counts may take time to compute. Use smaller values for fast iteration.
- The app caches runs for identical parameter sets.
