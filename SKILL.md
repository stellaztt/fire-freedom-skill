---
name: fire-freedom-tracker
description: Calculate years-to-financial-freedom from age, income, and expenses, compare the timeline against five investor-inspired acceleration strategies (Buffett, Munger, Dalio, Cathie Wood, Musk), and compute "guilt-free spending" budgets — how much a user can spend one-time or per year (luxury purchases, travel, a house down payment, milestone goals) WITHOUT delaying their financial-freedom date. Also analyzes an uploaded expense breakdown for per-category investor-style savings tips. Use this skill whenever a user asks about financial independence, FIRE, "多少年能财富自由", net worth targets, retirement timelines, how much they can afford to spend on something without derailing their goals, or wants investor-style advice on speeding up (or safely enjoying) their path to financial freedom.
---

# FIRE / 财富自由追踪 Skill

## What this skill does

1. Takes a user's current age, monthly income (salary + side income), monthly
   expenses, and current investable savings.
2. Computes their **FI Number** (target net worth) using the 4%-rule
   (`annual expenses / safe withdrawal rate`, default 25x annual expenses).
3. Simulates year-by-year compounding to estimate **years until financial
   freedom**, both with and without investment growth.
4. Runs five **investor-inspired scenarios** — each nudges ONE real lever from
   that investor's actual playbook (not generic advice) — and shows how many
   years each strategy could shave off the timeline:
   - **Buffett** — automate saving first / live below your means (+savings rate)
   - **Munger** — avoid stupid mistakes: no debt, no panic-selling (+steadier return)
   - **Dalio** — diversify (all-weather style) to reduce drawdown drag (+steadier return)
   - **Cathie Wood** — a calculated growth/conviction bet on disruptive assets (+return, +risk)
   - **Musk** — build a second, compounding income engine instead of relying on one salary
5. **(v2) "Guilt-free spending" budget.** If the user is willing to reach
   financial freedom a little later than the fastest possible date, they can
   spend the "buffer" now instead — on a luxury purchase, travel, a house
   down payment, etc. — without moving their target date at all. Given a
   `target_age` (must be ≥ the fastest possible FI age), the skill computes:
   - a **one-time budget** (safe to spend right now, once)
   - a **sustainable annual budget** (safe to spend every year, recurring)
   Both are solved in closed form (present-value / payment math — the same
   idea as Excel's `PV`/`PMT` functions) so they're exact, not simulated.
6. **(v2) Expense breakdown analysis.** If the user shares or pastes their
   expense categories (e.g. rent, dining, shopping, subscriptions — however
   they track it), the skill flags which categories are outsized relative to
   income (using category-aware thresholds — housing to ~30-40% of income,
   dining to ~10-15%, etc.) with an investor-flavored tip, and computes how
   many months/years sooner they'd hit FI if they trimmed that one category
   by 20% and redirected it to savings.
7. **(v2) Milestone / life-goal feasibility.** Given a list of big one-time
   goals (house down payment, wedding, car, further education, a big trip —
   in whatever order the user wants to fund them), the skill draws them down
   cumulatively against the one-time guilt-free-spending pool and flags
   whether each still fits without delaying financial freedom, and by how
   many years if it doesn't.

## How to use this skill

When a user gives you their age, income, and expenses (in any order, any
currency), run the calculator:

```bash
python3 scripts/fire_calculator.py \
  --age <age> \
  --salary <monthly salary income> \
  --side-income <monthly side income, default 0> \
  --expenses <monthly expenses> \
  --savings <current investable savings, default 0> \
  --return-rate <expected annual return, default 0.07> \
  --withdrawal-rate <safe withdrawal rate, default 0.04> \
  --currency "¥"
```

If the user hasn't given all the numbers, ask for: current age, monthly
income (salary + any side income separately if possible), monthly expenses,
and current savings/investments (0 if none). Reasonable defaults: 7% expected
annual return (rough real-world equity-heavy portfolio average), 4% safe
withdrawal rate (the standard FIRE-community rule of thumb).

Then present the results conversationally — don't just paste the raw
terminal output. Translate the numbers into a short, encouraging summary:
current trajectory, years to FI, and which ONE investor strategy would help
them most given their actual numbers (e.g., someone with a very low savings
rate benefits most from "Buffett mode"; someone with only one income stream
benefits most from "Musk mode").

For deeper color on any of the five investors' philosophy — to explain *why*
a scenario works, or to write content/scripts about it — read
`reference/investor_playbook.md`.

### Guilt-free spending: "how much can I spend on X without delaying FI?"

This is the question to reach for `--target-age` on. Ask the user: "if you're
willing to reach financial freedom a bit later than the fastest possible
date, how much later are you comfortable with?" Then run:

```bash
python3 scripts/fire_calculator.py --age ... --salary ... --expenses ... --savings ... \
  --target-age <fastest_age + however many years they're comfortable delaying>
```

This prints a **one-time budget** (safe to spend right now, once — a watch,
a trip, a down payment) and an **annual budget** (safe to spend every year,
recurring — travel, hobbies). Both are exact numbers: spend up to that
amount and the target date does not move. If the user hasn't picked a target
age, offer the fastest-possible age + 1/+2/+3 years as reference points so
they can see the trade-off (bigger delay → bigger spending budget).

### Expense breakdown analysis

If the user shares their expenses by category (pasted text, a table, or a
description like "rent is 3500, eating out is 1800..."), turn that into a
JSON file of `{"category": monthly_amount}` and run:

```bash
python3 scripts/fire_calculator.py --age ... --salary ... --expenses ... --savings ... \
  --expenses-json /path/to/expenses.json
```

This returns, per category: % of income, an investor-flavored tip if it's
outsized, and how many months/years sooner they'd hit FI by cutting that
category 20%. Summarize the single highest-impact category first — don't
dump the whole table on the user unprompted.

### Milestone / life-goal feasibility

If the user has specific big-ticket goals (house down payment at a certain
age, a wedding, a car, a trip), build a JSON list of
`[{"name": ..., "amount": ...}, ...]` in the order they'd actually fund them,
and run:

```bash
python3 scripts/fire_calculator.py --age ... --salary ... --expenses ... --savings ... \
  --target-age <their target age> --milestones-json /path/to/goals.json
```

This draws each goal down against the one-time guilt-free-spending pool
(cumulatively, in the order given) and flags whether it still fits, or by
how many years it would delay their target if it doesn't. If the user hasn't
set a `--target-age`, the milestones are checked against the *fastest*
possible trajectory's pool (which will usually be $0 — nudge them to pick a
target age first if they want real headroom for milestones).

## Important caveats to communicate to the user

- This is a simplified deterministic model (constant assumed return), not a
  Monte Carlo simulation — real markets are volatile and returns vary year to
  year. Treat the output as a directional estimate, not a guarantee.
- The 4% rule is a rough historical U.S.-market heuristic; users in other
  markets/currencies or with different risk tolerance may want a more
  conservative withdrawal rate (e.g., 3.5%).
- The "Cathie Wood" scenario assumes higher return AND higher risk/volatility
  — flag this explicitly, don't present it as a free lunch.
- The guilt-free spending budgets assume the user actually sticks to the
  slower `target_age` timeline going forward — spending the one-time budget
  AND continuing to under-save relative to the fastest pace will compound
  into real delay. Make this explicit if the user seems to be stacking both.
- The milestone checker assumes goals are funded in the order given and all
  draw from the same one-time pool — if the user wants to know which order
  minimizes delay, sort cheapest-or-most-important first.
- This tool does not constitute financial advice. Always note that for real
  investment decisions, the user should consult a licensed financial advisor.

## Files

- `scripts/fire_calculator.py` — the calculator (also runnable interactively
  with no arguments; it will prompt for each input). v2 adds `--target-age`,
  `--expenses-json`, and `--milestones-json`.
- `reference/investor_playbook.md` — deeper synthesis of each investor's
  wealth-building philosophy, concrete tactics, spending/reward philosophy,
  and quotable lines, with source links. Useful for generating advice,
  explainers, or video scripts.
