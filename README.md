# 🔥 FIRE Freedom Tracker — Claude Skill

A Claude Skill that calculates **years to financial freedom** from your age,
income, and expenses — then compares your timeline against five
investor-inspired acceleration strategies: **Warren Buffett, Charlie Munger,
Ray Dalio, Cathie Wood, and Elon Musk.**

## What it does

Input: current age, monthly income (salary + side income), monthly expenses,
current savings.

Output:
- Your **FI Number** (target net worth, 4%-rule)
- **Years to financial freedom**, with vs. without investment compounding
- Five **"what if you invested like ___" scenarios**, each modeling ONE real
  lever from that investor's actual playbook — not generic advice:

| Investor | Lever it changes |
|---|---|
| Buffett | Save-first automation + lower lifestyle cost → higher savings rate |
| Munger | Avoid debt/panic-selling → steadier average return |
| Dalio | All-weather diversification → smoother compounding, less drawdown drag |
| Cathie Wood | Conviction bet on disruptive growth → higher return, higher risk |
| Musk | Second compounding income engine → income itself grows over time |

## v2: guilt-free spending

Pick a financial-freedom age slightly later than the fastest possible one,
and get back exactly how much you can spend — once, or every year — without
moving that date at all:

- **One-time budget** — a watch, a trip, a house down payment
- **Annual budget** — recurring travel/hobby/reward money
- **Expense breakdown** — upload your categories, get investor-style tips +
  "cut this 20%, retire N months sooner" per category
- **Milestone check** — house down payment, wedding, car, etc. drawn down
  against your one-time budget, flagging if/when they'd delay your target

```bash
python3 scripts/fire_calculator.py --age 28 --salary 15000 --side-income 2000 \
  --expenses 8000 --savings 100000 --target-age 44 \
  --expenses-json expenses.json --milestones-json goals.json
```

`expenses.json`: `{"rent": 3500, "dining": 1800, ...}` (monthly amounts).
`goals.json`: `[{"name": "house down payment", "amount": 300000}, ...]`.

## Quick start

```bash
python3 scripts/fire_calculator.py \
  --age 28 --salary 15000 --side-income 2000 \
  --expenses 8000 --savings 100000 \
  --return-rate 0.07 --withdrawal-rate 0.04 --currency "¥"
```

Or run it with no arguments for an interactive prompt (bilingual CN/EN).

## Install as a Claude Skill

1. Clone or download this repo.
2. Drop the folder into your Claude Skills directory (or point Claude to it
   via your project/plugin config).
3. Ask Claude things like *"我今年28岁，月薪1万5，月支出8千，我多久能财富自由？"*
   or *"How many years until I'm financially independent?"* — Claude will
   invoke the skill automatically.

## Files

```
fire-freedom-skill/
├── SKILL.md                        # skill definition & instructions
├── scripts/
│   └── fire_calculator.py          # the calculator (CLI + interactive)
└── reference/
    └── investor_playbook.md        # deep-dive on each investor's philosophy,
                                     # tactics, quotes, and source links
```

## Disclaimer

This is a simplified educational model (constant assumed return, deterministic
math), not financial advice and not a market forecast. The "Cathie Wood"
high-growth scenario in particular assumes higher risk alongside higher
return. Consult a licensed financial advisor for real investment decisions.

## License

MIT — use it, fork it, remix it.
