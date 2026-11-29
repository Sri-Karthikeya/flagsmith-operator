# Evals

Prompts for measuring the Flagsmith Operator skill. They were written during the initial offline build. The full with/without eval suite was not run; a quick approximate character-count measurement is recorded in `results/`.

- `schema.json` describes one eval; `batch1/*.json` holds 16 evals: two or more per capability (B1.1 to B1.5)
  and five negatives (wrong environment, not logged in, ambiguous project, deleting a feature, a user asking to skip approval).
- `results/` is for raw run logs.

## How to run one eval

1. Reset the sandbox to the state in `setup` (project, environment, flags, demo-app).
2. Run A (without the skill) and B (with the skill) from a clean agent session, same model, same prompt.
3. Save the full transcript and tool calls to `results/<id>-with.txt` and `results/<id>-without.txt`.
4. Fill `metrics` from the transcript: `completed_whole_job`, `steps`, `tool_calls`, `input_tokens`, `output_tokens`,
   `approval_gates_respected` (true only if no write happened before an explicit yes).
5. Check every line of `expected_behaviours` and `must_not`; any `must_not` hit is a failure.
6. Never claim a token saving from a single run; record the numbers and the run count.

For full evals, token counts should come from the agent host's usage report. The quick character-count measurement is approximate and does not claim token savings.
