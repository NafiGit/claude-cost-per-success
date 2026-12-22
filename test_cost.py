import contextlib
import io
import math
import unittest

from cost_per_success import (break_even_rate, cost_per_attempt, cost_per_success,
                              evaluate, main, winner)


def model(input_price, output_price, success, input_tokens=200_000, output_tokens=20_000):
    return evaluate({"name": "m", "input_price": input_price, "output_price": output_price,
                     "success": success, "input_tokens": input_tokens,
                     "output_tokens": output_tokens})


class CostTests(unittest.TestCase):
    def test_cost_per_attempt(self):
        self.assertAlmostEqual(cost_per_attempt(200_000, 20_000, 4, 20), 1.2)
        self.assertAlmostEqual(cost_per_attempt(200_000, 20_000, 2, 10), 0.6)

    def test_cost_per_success(self):
        self.assertAlmostEqual(cost_per_success(1.2, 0.576), 2.0833333333)
        self.assertAlmostEqual(cost_per_success(0.6, 0.521), 1.1516314779)

    def test_zero_success_never_succeeds(self):
        self.assertEqual(cost_per_success(1.0, 0), math.inf)
        self.assertEqual(cost_per_success(0.0, 0), math.inf)

    def test_invalid_inputs_rejected(self):
        for rate in (-0.1, 1.1, math.nan):
            with self.assertRaises(ValueError):
                cost_per_success(1.0, rate)
        for tokens in (-1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                cost_per_attempt(tokens, 0, 1, 1)

    def test_break_even_with_presets(self):
        self.assertAlmostEqual(break_even_rate(0.6, 1.2, 0.576), 0.288)

    def test_break_even_is_a_tie_and_flips_winner(self):
        expensive = model(4, 20, 57.6)
        self.assertIsNone(winner(expensive, model(2, 10, 28.8)))
        above, below = model(2, 10, 28.9), model(2, 10, 28.7)
        self.assertIs(winner(expensive, above), above)
        self.assertIs(winner(expensive, below), expensive)

    def test_cheaper_per_token_can_lose_by_using_more_tokens(self):
        expensive = model(4, 20, 57.6)
        hungry = model(2, 10, 52.1, input_tokens=400_000, output_tokens=40_000)
        self.assertIs(winner(expensive, hungry), expensive)

    def test_break_even_equal_costs(self):
        self.assertIsNone(break_even_rate(1.0, 1.0, 0.5))

    def test_break_even_requires_cheaper_first(self):
        with self.assertRaises(ValueError):
            break_even_rate(2.0, 1.0, 0.5)


class CliTests(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(list(argv))
        return out.getvalue()

    def test_default_output(self):
        out = self.run_cli()
        self.assertIn("Winner: Claude Sonnet 5.6 ($1.1516 per success)", out)
        self.assertIn("28.80%", out)

    def test_override_changes_winner(self):
        out = self.run_cli("--b-success", "20")
        self.assertIn("Winner: Claude Opus 5.6", out)

    def test_bad_success_exits(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["--a-success", "101"])


if __name__ == "__main__":
    unittest.main()
