#!/usr/bin/env python3
"""Compare LLM coding agents by expected cost per successful task.

Prices and success rates in the presets are the launch-post figures (Anthropic,
Dec 21 2026). Token counts are DEMO DATA: replace them with your own.
"""

import argparse
import math

PRESETS = {
    "a": {"name": "Claude Opus 5.6", "input_price": 4.0, "output_price": 20.0, "success": 57.6},
    "b": {"name": "Claude Sonnet 5.6", "input_price": 2.0, "output_price": 10.0, "success": 52.1},
}
DEMO_INPUT_TOKENS = 200_000
DEMO_OUTPUT_TOKENS = 20_000


def cost_per_attempt(input_tokens, output_tokens, input_price, output_price):
    """Dollars for one attempt. Prices are dollars per million tokens."""
    for value in (input_tokens, output_tokens, input_price, output_price):
        if not math.isfinite(value) or value < 0:
            raise ValueError("tokens and prices must be finite and >= 0")
    return input_tokens / 1e6 * input_price + output_tokens / 1e6 * output_price


def cost_per_success(attempt_cost, success_rate):
    """Expected dollars per success. success_rate is a fraction from 0 to 1.

    A rate of 0 never succeeds, so the cost is infinite.
    """
    if not math.isfinite(success_rate) or not 0 <= success_rate <= 1:
        raise ValueError("success rate must be between 0 and 1")
    if success_rate == 0:
        return math.inf
    return attempt_cost / success_rate


def break_even_rate(cheap_attempt_cost, other_attempt_cost, other_success_rate):
    """Success rate at which the cheaper model ties the other one.

    Above this rate the cheaper model wins; below it, it loses. Returns None
    when neither model is cheaper per attempt.
    """
    if math.isclose(cheap_attempt_cost, other_attempt_cost):
        return None
    if cheap_attempt_cost > other_attempt_cost:
        raise ValueError("first argument must be the cheaper attempt cost")
    return other_success_rate * cheap_attempt_cost / other_attempt_cost


def evaluate(model):
    """Return a copy of model with 'attempt' and 'per_success' costs added.

    model['success'] is a percentage from 0 to 100.
    """
    attempt = cost_per_attempt(
        model["input_tokens"], model["output_tokens"],
        model["input_price"], model["output_price"],
    )
    return {**model, "attempt": attempt,
            "per_success": cost_per_success(attempt, model["success"] / 100)}


def winner(a, b):
    """Return the evaluated model with the lower cost per success, or None on a tie."""
    if math.isclose(a["per_success"], b["per_success"]):
        return None
    return a if a["per_success"] < b["per_success"] else b


def money(value):
    return "never" if math.isinf(value) else f"${value:,.4f}"


def report(a, b):
    """Build the comparison table and verdict for two evaluated models."""
    rows = [
        ("Model", a["name"], b["name"]),
        ("Input $/M tokens", f"${a['input_price']:g}", f"${b['input_price']:g}"),
        ("Output $/M tokens", f"${a['output_price']:g}", f"${b['output_price']:g}"),
        ("Success rate", f"{a['success']:g}%", f"{b['success']:g}%"),
        ("Input tokens/attempt", f"{a['input_tokens']:,.0f}", f"{b['input_tokens']:,.0f}"),
        ("Output tokens/attempt", f"{a['output_tokens']:,.0f}", f"{b['output_tokens']:,.0f}"),
        ("Cost per attempt", money(a["attempt"]), money(b["attempt"])),
        ("Cost per success", money(a["per_success"]), money(b["per_success"])),
    ]
    widths = [max(len(row[i]) for row in rows) for i in range(3)]
    lines = [f"{r[0]:<{widths[0]}}  {r[1]:>{widths[1]}}  {r[2]:>{widths[2]}}" for r in rows]
    lines.insert(1, "-" * (sum(widths) + 4))
    lines.append("")

    best = winner(a, b)
    if best is None:
        lines.append("Winner: tie on expected cost per success")
    else:
        lines.append(f"Winner: {best['name']} ({money(best['per_success'])} per success)")

    cheap, other = sorted((a, b), key=lambda m: m["attempt"])
    rate = break_even_rate(cheap["attempt"], other["attempt"], other["success"] / 100)
    if rate is None:
        lines.append("Break-even: attempts cost the same, so the higher success rate wins")
    else:
        lines.append(f"Break-even: {cheap['name']} (cheaper per attempt) wins above "
                     f"{rate * 100:.2f}% success; it is at {cheap['success']:g}%")
    return "\n".join(lines)


def non_negative(text):
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError(f"must be a finite number >= 0, got {text}")
    return value


def percentage(text):
    value = non_negative(text)
    if value > 100:
        raise argparse.ArgumentTypeError(f"must be from 0 to 100, got {text}")
    return value


def build_parser():
    parser = argparse.ArgumentParser(
        description="Expected cost per success for two LLM coding agents.",
        epilog="Default token counts are demo data, not measurements. "
               "Success rates are percentages; prices are $ per million tokens.",
    )
    for key, preset in PRESETS.items():
        group = parser.add_argument_group(f"model {key.upper()} (default: {preset['name']})")
        group.add_argument(f"--{key}-name", default=preset["name"], metavar="NAME")
        for field, kind in (("input_price", non_negative), ("output_price", non_negative),
                            ("success", percentage)):
            group.add_argument(f"--{key}-{field.replace('_', '-')}", type=kind,
                               default=preset[field], metavar="N",
                               help=f"default: {preset[field]:g}")
        for field, demo in (("input_tokens", DEMO_INPUT_TOKENS),
                            ("output_tokens", DEMO_OUTPUT_TOKENS)):
            group.add_argument(f"--{key}-{field.replace('_', '-')}", type=non_negative,
                               default=demo, metavar="N",
                               help=f"per attempt; demo default: {demo}")
    return parser


def main(argv=None):
    args = vars(build_parser().parse_args(argv))
    fields = ("name", "input_price", "output_price", "success", "input_tokens", "output_tokens")
    a, b = (evaluate({f: args[f"{key}_{f}"] for f in fields}) for key in PRESETS)
    print(report(a, b))
    print("\nToken counts default to DEMO DATA. Use your own measurements.")


if __name__ == "__main__":
    main()
