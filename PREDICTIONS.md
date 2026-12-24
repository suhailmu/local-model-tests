# Predictions and decision rule (written 2026-12-21, before any test item was sent to either model)

Models: `qwen4:35b-a3b` (MLX, mixed 4/8-bit, 35B total / 3B active) and `muse-glimmer-1.5:30b-nvfp4` (MLX, NVFP4, dense 30B).
Same runtime (Ollama 0.40.25), same Mac (M5 Max, 128 GB), each maker's default sampling (temperature 1.0, top_p 0.95, top_k 20 / 64),
speculative decoding as shipped for both, one request at a time. Seen before writing this: one smoke question (ARR/NNT), both right at
every thinking level; about 125-150 tok/s for Qwen4 and 60-100 for Glimmer; Glimmer still thinks when thinking is set to off.

| # | Test | Expectation | Counts against it |
|---|---|---|---|
| H1 | Speed | Qwen4 generates at least 1.5x as many tokens/s, and finishes an abstract at least 1.5x sooner | ratio below 1.2 |
| H2 | Metadata: study type (105 abstracts, PubMed's labels) | Both 75-90%; difference within 7 points | 95% CI of the paired difference excludes 0 |
| H3 | Metadata: MeSH headings | Glimmer higher F1 by about 0.03 (dense model, more active parameters) | Qwen4 equal or higher |
| H4 | Inference from abstracts (42 claims) | Both at least 90%; the errors are mostly "not stated" called true or false | either below 80% |
| H5 | Knowledge: MMLU-Pro and SimpleQA Verified | Within 5 points on MMLU-Pro; both below 35% on SimpleQA; Glimmer admits not knowing more often | gap over 10 points on MMLU-Pro |
| H6 | Logic and arithmetic (42 generated problems, thinking high) | Both at least 85% | either below 70% |
| H7 | Code (4 C++ tasks from the December bake-off, 8 Python tasks, 3 tries each) | Glimmer at least equal; stuck-payments again the hardest | Qwen4 ahead by 3 or more solved tries |
| H8 | DSPy typed output | Both parse at least 98% with either adapter | below 95% |
| H9 | DSPy GEPA, each model optimising itself | Test score up by at least 0.05 for both | CI of the gain includes 0 |

**Decision rule.** For PubMed metadata and DSPy (the uses that matter most here) the winner is the model whose paired 95% bootstrap CI on the
main score excludes zero in its favour. If neither does, it is a tie on quality and speed decides. Knowledge, inference, logic and code are
reported separately and do not override that.

## Amendment, 2026-12-21 23:00 (the author: "Speed is important, but capability is most important")

Written with the metadata test under way (Qwen4 finished, Glimmer low 83 of 105) and before any other test had started.

- Capability decides. PubMed metadata and DSPy come first, as before. If they tie, inference, logic, code and knowledge are compared next.
  Speed decides only if those tie too. (Before: speed broke a tie on metadata and DSPy directly.)
- Added runs: inference, logic and code again with thinking at `xhigh` for both models, their highest setting, because Glimmer's default and
  the published scores use it. They run after the original queue.

## Schedule change, 2026-12-21 23:05 (the Mac is needed from 06:30)

Tests stop at 05:30 on 22 December. Order: DSPy, inference, GEPA, code, logic, knowledge, summaries. GEPA's budget is cut from 420 to 300 metric
calls for both models, before either GEPA run started. DSPy's older chat format and the xhigh runs move to a later session. Where a test is cut
short, only items both models finished are compared.

Same evening, 23:06: Glimmer's metadata run at high thinking (41 s per abstract) was stopped after 2 abstracts and moves to a later session.
Knowledge now runs before logic, and logic problems alternate between the three kinds.

## Third test: very new AI papers, 2026-12-23 (written before any item was sent to either model)

The author asked whether abstracts from outside PubMed would change the result. 60 AI papers first submitted to arXiv from 15 to 22 December 2026,
6 for each of 10 primary categories, chosen at random. All are newer than both models' training data: Qwen4 was released on 4 December, and
Glimmer's stated knowledge cutoff is 28 February.

| # | Test | Expectation | Counts against it |
|---|---|---|---|
| A1 | Choose the authors' categories (60 papers, thinking low) | Primary category right for 60 to 75%; the models within 8 points of each other | a gap over 8 points |
| A2 | Hard claims (36, on the 12 abstracts with the most numbers), thinking low and high | Both between 85 and 97%, so below the 100% on PubMed claims; most errors on "not stated" | 100% again, or below 80% |
| A3 | Same order as on PubMed | No clear winner; Qwen4 at least 1.3x faster per item | a clear difference either way |

This test does not change the decision rule. It checks whether the PubMed result holds in a second field.

Before any claim was sent to a model, OpenAI Codex labelled all 36 without seeing the key. It agreed with all 36 labels and found a second possible
reading in 9. Those 9 were reworded with the same labels. Any reworded claim that a second blind check does not confirm is dropped before scoring.

The second check confirmed all 9 labels but still saw two readings in one (2612.37174v1, supported). It is dropped before scoring: 35 claims.
Added: the category test at high thinking for both models. No prediction was made for it.

Outcome: A1 partly right (Qwen4 72%, Glimmer 78%, 7 points apart; 78% is above my range). A2 wrong: both models judged all 35 claims correctly at both levels.
A3 right on the tie; Qwen4 was 3x faster per item on categories at low, and equal on claims at low. The high-thinking category run was stopped early and is not used.

## Fourth test: five everyday C++ tasks against Claude Sonnet 5.5, 2026-12-23 (written before Glimmer saw any of them)

The author asked for five more tests of Glimmer against Sonnet. The tasks are `tasks2/` in `model-bakeoff`: add a feature, fix three bugs, read a messy
bank CSV, apply a librarian's rules, and make a slow program fast. Sonnet 5.5 did them on 11 December, 3 attempts each, and solved 15 of 15 (one after the
repair turn). Glimmer gets the same requests, repair message and held-out tests, at high thinking, 3 attempts each.

| # | Expectation | Counts against it |
|---|---|---|
| E1 | Glimmer solves 11 to 14 of 15, so fewer than Sonnet | 15 of 15, or 10 or fewer |
| E2 | The speed-up task (e5) is the hardest for Glimmer | another task has more failures |
| E3 | Glimmer takes at least 8 times as long per attempt (Sonnet: 19 seconds) | below 8 times |

Rule: a difference of 2 attempts or fewer is a tie, as in the December tests.

Outcome: E1 yes (14 of 15). E2 yes (the only miss). E3 yes (8.5 times).

## Fifth test: LangGraph agents, 2026-12-23 (written before either model saw any scenario)

The author asked how reliably Qwen 4 or Glimmer can serve as the model in LangGraph. `langgraph_test/agent_bench.py`: 11 support-desk scenarios, one failure mode
each (argument values, chains, retries, refusals, missing data, a loop over 8 pages, an instruction hidden in data), and a router with typed output on 12
tickets. LangGraph 1.3.6, langchain-ollama 1.2.0, low thinking, 3 attempts each. Data are invented.

| # | Expectation | Counts against it |
|---|---|---|
| L1 | Both models solve at least 85% of the 33 agent attempts | either below 85% |
| L2 | Invalid tool calls are rare: under 2% of calls for both | 2% or more |
| L3 | The loop over 8 pages is the scenario with the most failures | another scenario has more |
| L4 | Router: the correct queue and order IDs in at least 33 of 36 for both | fewer |
| L5 | Qwen 4 is at least twice as fast for each attempt | less than twice |

Outcome (2 attempts, through the OpenAI-compatible address): L1 Glimmer yes (22 of 22), Qwen 4 no on the strict check (15 of 22). L2 yes (no invalid calls).
L3 no: the loop was always right there; the missing detail and the final line caused the misses. L4 yes with function calling (12 of 12 each, one attempt), no with
the default method of ChatOllama. L5 no, but close (1.9 times).

## Sixth test: the roles in a trial, 2026-12-23 (written before any item was sent to either model)

The author asked for a more difficult example than tagging: a hypertension drug tested in patients who can also have diabetes, so that the model must
separate the drug, the treated problem and the other conditions. Ten recent trials chosen by reading a PubMed search, six fields for each, low
thinking, 3 attempts. The featured example (lorundrostat, PMID 42778148) was chosen before any model saw it. The key is in `roles.py`. OpenAI
Codex labels the same abstracts without the key.

| # | Expectation | Counts against it |
|---|---|---|
| R1 | Both get at least 90% of the 180 fields right | either below 85% |
| R2 | Most errors are in the background treatments and in the conditions that only some patients had | most errors in the tested treatment or the treated problem |
| R3 | No clear difference: within 5 points | a gap over 5 points |

Outcome: R1 yes (Glimmer 177 of 180, Qwen 4 175 of 180). R2 yes (6 of the 8 errors). R3 yes: difference by abstract 1 point, 95% interval -3 to 6.
The blind labels of Codex matched the key on all 60 fields. After the run, one rule of the automatic check was corrected for both models (it rejected
"diabetes duration of 10 years or more", which only some patients had); that added 2 to each. Codex called two of the misses reasonable readings:
"type 2 diabetes" as the treated problem in 43199700 (2 misses of Glimmer) and no background treatment in 42680109 (1 miss of Qwen 4).
