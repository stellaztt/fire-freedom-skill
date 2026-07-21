#!/usr/bin/env python3
"""
FIRE / Financial Freedom Calculator  (v2)
财富自由计算器

Given age, income, and expenses, estimates how many years until
"financial freedom" (FI) — the point where a 4%-rule investment
portfolio can cover living expenses forever — and shows how that
timeline shifts under five investor-inspired strategies:

  Buffett  — automate saving first, live below your means
  Munger   — avoid stupid mistakes (debt, panic-selling, lifestyle creep)
  Dalio    — diversify for steadier, more reliable compounding
  Cathie Wood — take a calculated growth/conviction bet with part of the portfolio
  Musk     — reinvest into a second income engine, compound income itself

v2 additions — "guilt-free spending" tools:
  --target-age        pick a financial-freedom age LATER than the fastest
                       possible one, and get back exactly how much you can
                       spend (one-time AND per year) without pushing that
                       date back at all.
  --expenses-json      upload a {"category": monthly_amount, ...} file and
                       get investor-style commentary + "cut this 20%, retire
                       N months sooner" per category.
  --milestones-json    upload a [{"name":..., "amount":...}, ...] list of
                       big life goals (house down payment, wedding, etc.)
                       and see whether they fit inside your one-time
                       spending budget, and if not, by how much they'd
                       delay your target date.

Usage (interactive):
    python3 fire_calculator.py

Usage (non-interactive / scriptable):
    python3 fire_calculator.py --age 28 --salary 12000 --side-income 1000 \
        --expenses 8000 --savings 50000 --return-rate 0.07 --withdrawal-rate 0.04 \
        --target-age 44 --expenses-json my_expenses.json --milestones-json my_goals.json

All money figures are MONTHLY unless noted. Currency-agnostic (works in
CNY, USD, etc. — just be consistent).
"""

import argparse
import json
import math
import sys


# ---------------------------------------------------------------------------
# Core FI math
# ---------------------------------------------------------------------------

def years_to_fi(current_savings, annual_savings, annual_return, fi_number, max_years=100):
    """Simulate year-by-year compounding until balance crosses fi_number.
    Returns (years, final_balance) — years is a float (fractional last year)."""
    balance = current_savings
    if annual_savings <= 0 and balance < fi_number:
        return None, balance  # never reaches FI on this trajectory

    for year in range(1, max_years + 1):
        start_balance = balance
        balance = balance * (1 + annual_return) + annual_savings
        if balance >= fi_number:
            growth_this_year = balance - start_balance
            if growth_this_year > 0:
                frac = (fi_number - start_balance) / growth_this_year
                frac = max(0.0, min(1.0, frac))
            else:
                frac = 1.0
            return (year - 1) + frac, balance
    return None, balance


def ln_years(rate, pmt, pv, fv):
    """Closed-form years-to-FI (matches years_to_fi() to ~0.01yr): solves
    pv*(1+r)^n + pmt*((1+r)^n - 1)/r = fv  for n."""
    if rate == 0:
        return (fv - pv) / pmt if pmt else None
    numerator = fv + pmt / rate
    denominator = pv + pmt / rate
    if numerator <= 0 or denominator <= 0:
        return None
    return math.log(numerator / denominator) / math.log(1 + rate)


def pv_required(rate, nper, pmt, fv):
    """Present value needed today so that, with regular pmt/yr at rate, you
    reach fv in exactly nper years. (Closed-form equivalent of Excel PV().)"""
    return (fv - pmt * (((1 + rate) ** nper - 1) / rate)) / (1 + rate) ** nper


def pmt_required(rate, nper, pv, fv):
    """Regular annual payment needed so that, starting from pv at rate, you
    reach fv in exactly nper years. (Closed-form equivalent of Excel PMT().)"""
    return (fv - pv * (1 + rate) ** nper) * rate / ((1 + rate) ** nper - 1)


def compute_baseline(current_age, monthly_salary, monthly_side_income, monthly_expenses,
                      current_savings, annual_return, withdrawal_rate):
    annual_income = (monthly_salary + monthly_side_income) * 12
    annual_expenses = monthly_expenses * 12
    annual_savings = annual_income - annual_expenses
    savings_rate = (annual_savings / annual_income) if annual_income > 0 else 0
    fi_number = annual_expenses / withdrawal_rate if withdrawal_rate > 0 else float("inf")

    years, final_balance = years_to_fi(current_savings, annual_savings, annual_return, fi_number)
    years_no_growth, _ = years_to_fi(current_savings, annual_savings, 0.0, fi_number)

    return {
        "annual_income": annual_income,
        "annual_expenses": annual_expenses,
        "annual_savings": annual_savings,
        "savings_rate": savings_rate,
        "fi_number": fi_number,
        "years": years,
        "years_no_growth": years_no_growth,
        "fi_age": (current_age + years) if years is not None else None,
    }


def investor_scenarios(current_age, monthly_salary, monthly_side_income, monthly_expenses,
                        current_savings, annual_return, withdrawal_rate):
    """Return a dict of scenario_name -> years_to_fi under five investor-inspired tweaks.
    Each scenario nudges ONE lever, matching the investor's real playbook, so the
    comparison shows *why* each strategy helps, not just a magic number."""
    annual_expenses = monthly_expenses * 12
    fi_number = annual_expenses / withdrawal_rate if withdrawal_rate > 0 else float("inf")
    base_annual_income = (monthly_salary + monthly_side_income) * 12
    base_annual_savings = base_annual_income - annual_expenses

    scenarios = {}

    buffett_savings = base_annual_savings + 0.08 * base_annual_income
    scenarios["Buffett — 自动储蓄 + 降低生活成本"] = years_to_fi(
        current_savings, buffett_savings, annual_return, fi_number)[0]

    scenarios["Munger — 避免犯蠢（不负债/不追涨杀跌）"] = years_to_fi(
        current_savings, base_annual_savings, annual_return + 0.015, fi_number)[0]

    scenarios["Dalio — 全天候分散配置，减少回撤拖累"] = years_to_fi(
        current_savings, base_annual_savings, annual_return + 0.01, fi_number)[0]

    scenarios["Cathie Wood — 押注高成长赛道（高波动）"] = years_to_fi(
        current_savings, base_annual_savings, annual_return + 0.03, fi_number)[0]

    balance = current_savings
    side_annual = monthly_side_income * 12 if monthly_side_income > 0 else 0.15 * base_annual_income
    other_annual_savings = base_annual_savings - side_annual
    years_musk = None
    sim_side = side_annual
    for year in range(1, 101):
        start_balance = balance
        total_savings_this_year = other_annual_savings + sim_side
        balance = balance * (1 + annual_return) + total_savings_this_year
        sim_side *= 1.20
        if balance >= fi_number:
            growth_this_year = balance - start_balance
            frac = (fi_number - start_balance) / growth_this_year if growth_this_year > 0 else 1.0
            years_musk = (year - 1) + max(0.0, min(1.0, frac))
            break
    scenarios["Musk — 打造第二收入引擎（副业复利增长）"] = years_musk

    return scenarios, fi_number


# ---------------------------------------------------------------------------
# v2: guilt-free spending tools
# ---------------------------------------------------------------------------

def safe_to_spend(current_age, target_age, current_savings, annual_savings,
                   annual_return, fi_number):
    """Given a target FI age LATER than (or equal to) the fastest possible one,
    return the one-time and annual amounts you can spend on yourself while
    still hitting that exact target date."""
    target_years = target_age - current_age
    if target_years <= 0:
        return None
    req_pv = pv_required(annual_return, target_years, annual_savings, fi_number)
    one_time_budget = max(0.0, current_savings - req_pv)
    req_pmt = pmt_required(annual_return, target_years, current_savings, fi_number)
    annual_budget = max(0.0, annual_savings - req_pmt)
    return {
        "target_years": target_years,
        "one_time_budget": one_time_budget,
        "annual_budget": annual_budget,
        "monthly_budget": annual_budget / 12,
    }


# category name (substring match) -> (moderate_threshold, high_threshold) as % of monthly income
CATEGORY_THRESHOLDS = {
    "房租": (0.30, 0.40), "房贷": (0.30, 0.40), "住": (0.30, 0.40),
    "餐": (0.10, 0.15), "吃": (0.10, 0.15),
    "交通": (0.06, 0.10), "车": (0.06, 0.10),
    "购物": (0.08, 0.15), "买": (0.08, 0.15),
    "娱乐": (0.04, 0.08), "订阅": (0.04, 0.08),
    "旅行": (0.05, 0.10), "旅游": (0.05, 0.10),
}
DEFAULT_THRESHOLDS = (0.08, 0.15)


def analyze_expenses(categories, monthly_income, annual_savings, current_savings,
                      annual_return, fi_number, baseline_years, cut_pct=0.20):
    """categories: dict of {name: monthly_amount}.
    Returns a list of per-category dicts: pct of income, investor-style tip,
    and how many years sooner you'd hit FI if you permanently cut this
    category by cut_pct and redirected the savings."""
    results = []
    for name, amount in categories.items():
        pct = (amount / monthly_income) if monthly_income else 0.0
        mod, high = DEFAULT_THRESHOLDS
        for key, (m, h) in CATEGORY_THRESHOLDS.items():
            if key in name:
                mod, high = m, h
                break
        if pct > high:
            tip = f"🧠 芒格视角：「{name}」占月收入 {pct*100:.1f}%，偏高——这是最值得优先优化、避免长期拖累的一项"
        elif pct > mod:
            tip = f"🐢 巴菲特视角：「{name}」还有精简空间（{pct*100:.1f}%），建议定期复盘是否物有所值"
        else:
            tip = f"✅ 「{name}」占比 {pct*100:.1f}%，保持得很好，继续维持"

        new_pmt = annual_savings + amount * 12 * cut_pct
        new_years = ln_years(annual_return, new_pmt, current_savings, fi_number)
        accel = (baseline_years - new_years) if (baseline_years is not None and new_years is not None) else None

        results.append({
            "category": name,
            "monthly_amount": amount,
            "pct_of_income": pct,
            "tip": tip,
            "accel_years_if_cut_20pct": accel,
        })
    return results


def check_milestones(milestones, one_time_pool, current_savings, annual_savings,
                      annual_return, fi_number, target_years):
    """milestones: list of {"name": str, "amount": float}, in the order you'd
    fund them. Draws down the shared one-time spending pool cumulatively and
    flags whether each still fits without delaying your target FI date."""
    results = []
    cumulative = 0.0
    for m in milestones:
        cumulative += m["amount"]
        remaining = one_time_pool - cumulative
        if remaining >= 0:
            status = "✅ 不影响财富自由目标"
            delay = 0.0
        else:
            new_years = ln_years(annual_return, annual_savings, current_savings - cumulative, fi_number)
            if new_years is None:
                status = "❌ 超支过多，无法测算（现有存款不足以覆盖）"
                delay = None
            else:
                delay = new_years - target_years
                status = "⚠️ 会拖慢财富自由目标"
        results.append({
            "name": m["name"],
            "amount": m["amount"],
            "cumulative": cumulative,
            "remaining_pool": remaining,
            "status": status,
            "extra_delay_years": delay,
        })
    return results


# ---------------------------------------------------------------------------
# Formatting / reporting
# ---------------------------------------------------------------------------

def fmt_years(y):
    if y is None:
        return "不可达（当前储蓄率下无法实现，需提高收入或降低支出）"
    total_months = round(y * 12)
    yrs, months = divmod(total_months, 12)
    if months == 0:
        return f"{yrs} 年"
    return f"{yrs} 年 {months} 个月"


def print_report(current_age, base, scenarios, fi_number, currency="¥",
                  spend=None, expense_analysis=None, milestone_check=None):
    print("=" * 56)
    print("  财富自由追踪报告 / Financial Freedom Report")
    print("=" * 56)
    print(f"当前年龄：{current_age} 岁")
    print(f"年收入：{currency}{base['annual_income']:,.0f}")
    print(f"年支出：{currency}{base['annual_expenses']:,.0f}")
    print(f"年储蓄：{currency}{base['annual_savings']:,.0f}  (储蓄率 {base['savings_rate']*100:.1f}%)")
    print(f"财富自由目标金额 (FI Number, 25倍年支出)：{currency}{fi_number:,.0f}")
    print("-" * 56)
    print(f"按当前计划 + 投资复利：{fmt_years(base['years'])}"
          + (f"（预计 {base['fi_age']:.0f} 岁实现）" if base["fi_age"] else ""))
    print(f"若只存钱不投资（0% 回报对比）：{fmt_years(base['years_no_growth'])}")
    print("-" * 56)
    print("五位投资大佬加速方案对比 / Accelerator Scenarios:")
    print("-" * 56)
    baseline_years = base["years"]
    for name, y in scenarios.items():
        delta = ""
        if y is not None and baseline_years is not None:
            diff = baseline_years - y
            if diff > 0.05:
                delta = f"  （比当前计划快 {diff:.1f} 年）"
        print(f"  {name}: {fmt_years(y)}{delta}")

    if spend is not None:
        print("=" * 56)
        print(f"🎁 自由消费金 / Guilt-free spending budget (目标年龄 {current_age + spend['target_years']:.0f} 岁):")
        print("-" * 56)
        print(f"  一次性奖励额度 One-time: {currency}{spend['one_time_budget']:,.0f}")
        print(f"  年度奖励预算 Annual: {currency}{spend['annual_budget']:,.0f}"
              f"  (≈ {currency}{spend['monthly_budget']:,.0f} / 月)")
        print("  → 花在这个额度以内，完全不会推迟你的目标日期。")

    if expense_analysis is not None:
        print("=" * 56)
        print("💸 收支分析 / Expense breakdown:")
        print("-" * 56)
        for e in expense_analysis:
            accel_str = f"（减少20%可提前 {e['accel_years_if_cut_20pct']:.1f} 年）" if e["accel_years_if_cut_20pct"] else ""
            print(f"  {e['category']}: {currency}{e['monthly_amount']:,.0f}/月 "
                  f"({e['pct_of_income']*100:.1f}% 收入) {accel_str}")
            print(f"    {e['tip']}")

    if milestone_check is not None:
        print("=" * 56)
        print("🎯 人生里程碑 / Milestone feasibility:")
        print("-" * 56)
        for m in milestone_check:
            delay_str = f", 额外延迟 {m['extra_delay_years']:.1f} 年" if m["extra_delay_years"] else ""
            print(f"  {m['name']}: {currency}{m['amount']:,.0f} — {m['status']}{delay_str}")
    print("=" * 56)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def load_json_arg(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="FIRE / Financial Freedom Calculator (v2)")
    parser.add_argument("--age", type=float)
    parser.add_argument("--salary", type=float, help="月工资收入 monthly salary income")
    parser.add_argument("--side-income", type=float, default=0.0, help="月副业/其他收入")
    parser.add_argument("--expenses", type=float, help="月支出 monthly expenses")
    parser.add_argument("--savings", type=float, default=0.0, help="当前可投资资产 current investable savings")
    parser.add_argument("--return-rate", type=float, default=0.07, help="预期年化投资回报率，默认 0.07")
    parser.add_argument("--withdrawal-rate", type=float, default=0.04, help="安全提取率，默认 0.04 (4%% rule)")
    parser.add_argument("--currency", type=str, default="¥")
    parser.add_argument("--target-age", type=float, default=None,
                         help="目标财富自由年龄（可晚于最快年龄，用于计算自由消费金）")
    parser.add_argument("--expenses-json", type=str, default=None,
                         help='JSON file: {"category": monthly_amount, ...}')
    parser.add_argument("--milestones-json", type=str, default=None,
                         help='JSON file: [{"name": str, "amount": number}, ...]')
    args = parser.parse_args()

    if args.age is None or args.salary is None or args.expenses is None:
        print("交互模式 / Interactive mode — 按提示输入 (直接回车使用默认值):\n")
        age = float(input("当前年龄 Current age: ") or 28)
        salary = float(input("月工资收入 Monthly salary income: ") or 12000)
        side = float(input("月副业/其他收入 Monthly side income [0]: ") or 0)
        expenses = float(input("月支出 Monthly expenses: ") or 8000)
        savings = float(input("当前可投资资产 Current investable savings [0]: ") or 0)
        ret = input("预期年化回报率 Expected annual return [0.07]: ")
        ret = float(ret) if ret else 0.07
        wd = input("安全提取率 Safe withdrawal rate [0.04]: ")
        wd = float(wd) if wd else 0.04
        currency = "¥"
        target_age_input = input("目标财富自由年龄（留空=跳过自由消费金计算）: ")
        target_age = float(target_age_input) if target_age_input else None
        expenses_json = None
        milestones_json = None
    else:
        age, salary, side, expenses, savings = (
            args.age, args.salary, args.side_income, args.expenses, args.savings)
        ret, wd, currency = args.return_rate, args.withdrawal_rate, args.currency
        target_age = args.target_age
        expenses_json = load_json_arg(args.expenses_json) if args.expenses_json else None
        milestones_json = load_json_arg(args.milestones_json) if args.milestones_json else None

    base = compute_baseline(age, salary, side, expenses, savings, ret, wd)
    scenarios, fi_number = investor_scenarios(age, salary, side, expenses, savings, ret, wd)

    spend = None
    if target_age is not None:
        spend = safe_to_spend(age, target_age, savings, base["annual_savings"], ret, fi_number)
        if spend is None:
            print(f"⚠️ 目标年龄 {target_age} 必须大于当前年龄 {age}，已跳过自由消费金计算。\n")

    expense_analysis = None
    if expenses_json:
        monthly_income = salary + side
        expense_analysis = analyze_expenses(
            expenses_json, monthly_income, base["annual_savings"], savings, ret, fi_number, base["years"])

    milestone_check = None
    if milestones_json:
        pool = spend["one_time_budget"] if spend else 0.0
        target_years = spend["target_years"] if spend else base["years"]
        milestone_check = check_milestones(
            milestones_json, pool, savings, base["annual_savings"], ret, fi_number, target_years)

    print_report(age, base, scenarios, fi_number, currency, spend, expense_analysis, milestone_check)


if __name__ == "__main__":
    sys.exit(main())
