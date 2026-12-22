# Cost per success for LLM coding agents

![Cost per success calculator comparing Claude Opus 5.6 and Sonnet 5.6 with demo token counts](screenshot.png)

## The problem

Token price is not what you pay for a finished task. A coding agent that fails has
still spent its tokens, and you pay again to retry. A model that is cheaper per
token can lose if it succeeds less often or uses more tokens per attempt.

This tool compares two models by expected cost per successful task.

## Run it

Command line (Python 3, standard library only):

```sh
python3 cost_per_success.py
python3 cost_per_success.py --help
python3 cost_per_success.py --b-input-tokens 500000 --b-output-tokens 50000
```

`a` flags set the first model (Opus 5.6 preset), `b` flags the second (Sonnet 5.6
preset).

Page: open `index.html` in a browser. It is one file with no dependencies.

Tests:

```sh
python3 -m unittest -v test_cost
```

## Formula

```
cost per attempt = input_tokens/1e6 * input_price + output_tokens/1e6 * output_price
cost per success = cost per attempt / success rate
```

Break-even success rate for the model that is cheaper per attempt:

```
break-even = other model's success rate * cheaper attempt cost / other attempt cost
```

Above that rate the cheaper model wins; below it, it loses.

## Preset figures

| Model             | Input $/M | Output $/M | FrontierCode 2.0 Main |
|-------------------|----------:|-----------:|----------------------:|
| Claude Opus 5.6   |        $4 |        $20 |                 57.6% |
| Claude Sonnet 5.6 |        $2 |        $10 |                 52.1% |

Source: Anthropic launch post, Dec 21 2026:
https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6

Checked against the launch post on Dec 22, 2026.

## Token counts are demo data

The default 200,000 input and 20,000 output tokens per attempt are made-up
samples. They are not from the launch post or any benchmark run.

With equal token counts, Sonnet 5.6 wins these presets: $1.15 against $2.08 per
success, and it would need to fall to 28.8% success to tie. The result changes if
it uses more tokens. At these prices and success rates, Opus 5.6 wins once Sonnet
needs more than about 1.81 times as many tokens (input and output scaled
together). Measure your own token use and success rate.

## Limits

- Assumes independent retries until success, with the same average cost per
  attempt. Real agents often fail repeatedly on the same hard task.
- Assumes you can tell when an attempt failed. Review time is not counted.
- Ignores prompt caching, batch discounts and other price modifiers.
- Benchmark success rates may not match your tasks.
