Title: Evolution Simulator — 3‑Type Gene Model (Demo Script)

Purpose
- Explain, at a glance, what the simulator does and how to demo it.

1) What this simulates
- Types: A produces sperm only; B produces eggs only; C can act as either at a fractional rate.
- Time step: Monthly, with human-like defaults (≈1 egg per female; large sperm count but low effective viability).
- Fixed population: Each generation ends with exactly N individuals, sampled from newborns.
- No aging in this variant: We track only totals per type (A/B/C). No explicit mortality.

2) Core idea
- Gamete pools: Aggregate total eggs and total viable sperm each generation.
- Bottleneck: Births = min(total eggs, total viable sperm).
- Parent contributions: Fathers picked proportional to sperm contribution; mothers proportional to egg contribution.
- Inheritance: Each child inherits mother’s or father’s type with 50/50 chance.
- Mixed-type behavior (C):
  - C acts male with probability pB + c_self_mate_prop × pC
  - C acts female with probability pA + c_self_mate_prop × pC
  - Controls how often C×C pairings split roles (two distinct individuals; no selfing).

3) What you’ll see
- A line chart over generations with three curves:
  - Type A (male), Type B (female), Type C (mixed).
- Final proportions printed for the last generation.

4) Parameters to mention
- `N`: Total population size (e.g., 10,000).
- `generations`: How many steps to run (e.g., 400–500).
- `sperm_per_male` and `sperm_viability`: Large count × small viability → effective sperm supply.
- `eggs_per_female`: Typically 1 per month.
- `mixed_fractional`: Production fraction when C acts in a role.
- `c_self_mate_prop`: Share of C×C pairings that split roles.
- `seed`: Randomness control for reproducibility.

5) How to run the interactive demo
1. Install and launch:
   - `python -m pip install -r requirements.txt`
   - `streamlit run streamlit_app.py`
2. In the sidebar:
   - Adjust sliders for N, generations, sperm/egg parameters, mixed behavior, and initial fractions.
   - Press “Run simulation”.
3. The app renders the proportions plot and shows final values.

6) Quick narrative (for presenting live)
- “We start with an initial mix of A/B/C. Each step, we compute total eggs and total viable sperm. Births are limited by whichever is scarce. We then statistically assign mothers and fathers based on their contributions and let each child inherit one parent’s type. We keep population fixed at N by sampling the newborns. Over time, the proportions shift based on how supply limits and mixed-type behavior interact.”

7) Example talking points while showing the chart
- “Lower sperm viability can make sperm the bottleneck, changing how contributions of A and C affect births.”
- “Increasing `c_self_mate_prop` makes C×C pairing more effective, often stabilizing or boosting C’s share.”
- “Tweaking initial fractions demonstrates path dependence and the role of constraints.”

8) Code map
- Simulation entry: `evolution.py: run_gene_sim_realistic`
- Plot helper: `evolution.py: plot_history`
- Streamlit UI: `streamlit_app.py`
- CLI-style example: `evolution.py` main guard plots a static figure when run directly.

