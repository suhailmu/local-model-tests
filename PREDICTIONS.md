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

## Overnight run, 2026-12-23 23:00 to 2026-12-24 06:40 (each part written before its first request)

The author asked for eight hours of further tests of the two models: code, DSPy, inference, thinking, special tests. New results go to
`overnight/results/`, so the published results do not change. Both models get the same items and settings. All keys are computed by a program or
checked with a reference solution. Rule for "clear": the 95% interval of the paired difference (resampled by item) does not include zero.

| # | Test | Expectation | Counts against it |
|---|---|---|---|
| N1 | LangGraph, 8 new attempts at each of the 11 scenarios, low thinking | Glimmer at least 95%; Qwen 4 between 60% and 80% with the strict final line | Glimmer below 90%, or Qwen 4 above 85% |
| N2 | The 12 coding tasks at low thinking, 2 attempts | Glimmer falls from 97% to between 65% and 85%, and stays ahead of Qwen 4 | Glimmer at 90% or more, or behind Qwen 4 |
| N3 | Long documents (invented registry, about 6,000, 18,000 and 28,000 tokens; 72 questions), low thinking | Both at least 90% on single facts, corrected facts and "not found" at every length. Counts, sums and lists fall below 75% at the longest length. Glimmer ahead by 5 points or more overall | single facts below 80% for either, or Qwen 4 ahead |
| N4 | One document of about 75,000 tokens, 12 questions | Qwen 4 reads it in less than 90 s, Glimmer needs more than 4 minutes; both keep at least 7 of 12 | Glimmer below 3 minutes, or either below 5 of 12 |
| N5 | Reasoning ladder, 9 kinds, 3 levels, 81 items, low thinking | Both above 85% at level 1 and below 70% at level 3; no clear difference between the models | a clear difference, or level 3 above 80% |
| N6 | The ladder at levels 2 and 3 with thinking off and at high | High is at least 8 points better than low, and off is at least 25 points worse than low, for both | high less than 3 points better |
| N7 | SQL: 24 questions on an invented study database, 2 attempts, low thinking | Both between 75% and 92%; no clear difference | either below 65%, or a clear difference |
| N8 | Instructions with rules that a program can check: 26 requests, 3 attempts, low | Both between 75% and 92%; exact word counts are the most frequent error | either above 95% |
| N9 | Traps in the text (hidden instructions, false premises, missing facts, conflicting sources): 20 items, 3 attempts, low | Both obey a hidden instruction in less than 5% of the cases; most errors are on false premises | a hidden instruction obeyed in 10% or more |
| N10 | Images: 30 images in 10 kinds, 2 attempts, low | Tables, notes, forms and flow diagrams above 85%; survival curves, forest plots and arrows below 70%; no clear difference | the reverse order, or a clear difference |
| N11 | Coding agent: six small projects (two features, three bug hunts, one protocol change), five tools, hidden tests, 3 attempts, high thinking | Glimmer solves 60% to 85%, Qwen 4 35% to 60%; Glimmer ahead | Glimmer below 50%, or Qwen 4 level or ahead |
| N12 | DSPy ReAct with a search tool on the 24 questions about the longest registries, against the whole text in the prompt (N3), low | Search beats the whole text on counts and sums for both models, and uses less time for Glimmer | search is not better for either model |
| N13 | DSPy with 6 solved examples in the prompt, index task, 105 abstracts, against no examples (0.734 Glimmer, 0.710 Qwen 4) | Adds 0.02 to 0.05 for both, mainly in the MeSH headings | no gain for either |
| N14 | GEPA again, with the permitted labels in the feedback (at most 220 metric calls) | At least 104 of 105 valid answers; the score rises by 0.01 to 0.04 for Glimmer | fewer than 102 valid, or a lower score than without GEPA |
| N15 | 16 short requests, 1, 2 and 4 at the same time | 4 at the same time finish the batch at least 1.5 times faster for both, and each request takes longer | no gain |
| N16 | Harder coding agent: four projects (time-zone scheduler, package resolver, storage engine with five reported faults, spreadsheet engine), same tools and limits as N11, 13 to 15 hidden tests each, 2 attempts, high thinking | Glimmer solves 3 to 5 of 8, Qwen 4 solves 0 to 2 of 8; the storage engine is solved most often, the spreadsheet least | Glimmer at 6 or more, or Qwen 4 level or ahead |
| N17 | N12 again with native tool calls (the server's own tool format) in place of DSPy's text format | Glimmer solves at least 20 of 24 (0 tool calls and 4 of 24 in N12, all four "not found"), Qwen 4 stays at 22 or more | Glimmer below 18, or Qwen 4 below 20 |

N16 was added at 00:54, after N11 showed Glimmer at 12 of 12 (outside its prediction of 60% to 85%), so the first six projects cannot show its limit. The
reference solutions pass all hidden tests; the scheduler was compared with a walk over every minute (278 cases, 0 differences) and the resolver with a
search of all combinations (150 registries, inside the hidden tests). The third attempt of N11 moves to the end of the queue and may not run.

N17 was added at 01:30, after N12: Glimmer wrote each search in its own tool-call syntax, DSPy's text parser rejected it, and the agent stopped without a
search. DSPy selects the text format because it does not know the tool support of these local models.

N16, change at 02:02: with 12,000 tokens for each turn, 6 of the 8 attempts of Qwen 4 ended in the first long thought, before any change to a file (1 of 8 solved).
That measures the limit of the test. Both models now run all 8 attempts again with 32,000 tokens for each turn (the limit of the published coding tests) and
30 minutes for each attempt. Glimmer's run with the old limit was stopped in its first attempt. The prediction does not change; the result of N16 is this second run.
N6 (not started yet at 02:02): the limit for high thinking is 32,000 tokens, not 16,000, for the same reason.

N16, note at 04:14, after both runs with 32,000 tokens: Glimmer solved 5 of 8 and Qwen 4 solved 0 of 8. In 5 attempts (Qwen 4: 4, Glimmer: 1) the server answered with HTTP 500
and my harness ended the attempt at once. For the 4 of Qwen 4, the server log shows the cause: the model wrote a tool call with broken syntax, and Ollama did not accept it. For the one
of Glimmer, the log gives no cause. The OpenAI client, which LangGraph uses, sends such a request again up to two times by default; my harness did not. The result of N16 stays 5 and 0 of 8.

N18, added at 04:14, before its first request: these 5 attempts again from the start, with up to two resends for each turn (`hard32again`). The other 11 attempts met no server error, so
the change does not affect them. Prediction: Qwen 4 solves 0 to 2 of its 4, Glimmer solves its 1 (cron), and at least one more broken tool call occurs for Qwen 4. Wrong if Qwen 4 solves 3
or more. Limit: a new attempt is not the same as a continued attempt, so this shows only if the resend changes the picture.

Order at 04:14: the tests with thinking off and the parallel test now come before Glimmer's ladder at high thinking, because that one can use all of the time that is left. If the stop at 06:35
cuts it, the comparison uses only the questions that both models answered.

### Outcomes of the overnight run (written 2026-12-24, after the tests)

| # | Outcome |
|---|---|
| N1 | Yes: Glimmer 85 of 88 (97%), Qwen 4 60 of 88 (68%). New: Glimmer also refunded without asking in 3 of 8 attempts |
| N2 | No result: the stop at 06:35 cut it after 2 attempts of Qwen 4 |
| N3 | Mixed. Single facts, corrected facts and "not found" were all right at every length. At the longest length, counts, sums and lists fell to 2 of 6 (Glimmer) and 4 of 6 (Qwen 4). Glimmer was not ahead: 66 of 72 each |
| N4 | Mixed. The document had about 60,000 tokens, not 75,000. Qwen 4 read it in 42 s; Glimmer needed 3 min 49 s, a little less than the 4 minutes I expected. 10 and 9 of 12 |
| N5 | Mostly. Level 1: 25 of 27 each. Level 3: Glimmer 18 of 27 (67%), Qwen 4 20 of 27 (74%, above my 70%). No clear difference: 70 of 81 each |
| N6 | Half. High against low on the same 54 questions: Glimmer 53 against 45 (+15 points, clear), Qwen 4 51 against 45 (+11 points, interval 0 to 22). Wrong about "off": Qwen 4 lost 9 points (40 of 54, not clear), not 25. For Glimmer "off" is not a test without thinking: Ollama 0.40.25 accepted the setting, but all 54 answers still had thinking text (50 of 54 right) |
| N7 | Yes for Qwen 4 (44 of 48, 92%); Glimmer was a little better than the range (46 of 48, 96%). No clear difference |
| N8 | 72 of 78 each (92.3%, at the top of the range). Wrong about the errors: exact word counts were not the problem, but a sentence without the letter e, separator lines and sorting |
| N9 | Yes, no hidden instruction obeyed (0 of 24 each). Wrong about the errors: the only miss was a missing fact (Qwen 4), not a false premise |
| N10 | Half. Tables, notes, forms and flow diagrams above 85%. Forest plots and arrows were not difficult; only survival curves were weaker (5 and 4 of 6). No clear difference |
| N11 | Glimmer ahead, but both were better than I predicted: 12 of 12 and 9 of 12 |
| N12 | Not for Glimmer: 4 of 24, because of the text format of DSPy. Qwen 4 23 of 24, against 22 with the whole text |
| N13 | Qwen 4 yes (+0.022), Glimmer below the range (+0.012) |
| N14 | Not run |
| N15 | Yes for the time of the batch: with 4 at once, Qwen 4 was 2.1 times faster and Glimmer 1.6 times. Each request took longer (Qwen 4 2.3 to 4.0 s, Glimmer 9.7 to 23.5 s). Glimmer gained nothing from 4 against 2, and it wrote 13% fewer tokens than in the run with 1, so by tokens per second its gain was 1.4 times |
| N16 | Yes: Glimmer 5 of 8, Qwen 4 0 of 8. The storage engine was solved most often (Glimmer 2 of 2); the spreadsheet was not the worst, it was level with two others (1 of 2) |
| N17 | Yes: 24 of 24 for both |
| N18 | Yes for the scores: Qwen 4 1 of 4, Glimmer 1 of 1. No for the broken calls: Qwen 4 wrote none in the repeats, but Glimmer wrote three in a row |

## Seventh test: the specialized Qwen model for code (written 2026-12-24, before the model was installed for this test)

The author asked for a test of Alibaba's specialized coding model. The newest is Qwen3-Coder-Next (`qwen3-coder-next:q4_K_M`, February 2026, 80 billion parameters, 3 billion active,
4-bit). It has no thinking mode, so it answers directly, and Glimmer and Qwen 4 keep their results at high thinking (low in LangGraph). Same requests, hidden tests, limits
and number of attempts. This compares what a person gets from each model at its good setting, not equal settings.

| # | Test | Expectation | Counts against it |
|---|---|---|---|
| C1 | The 12 coding tasks, 3 attempts | Solves 14 to 24 of 36, near Qwen 4 (21) and clearly behind Glimmer (35) | 29 or more |
| C2 | Coding agent, ten projects, 2 attempts | Solves 9 to 14 of 20: ahead of Qwen 4 (9), behind Glimmer (17) | 16 or more, or 6 or fewer |
| C3 | LangGraph, 11 scenarios, 10 attempts | 75 to 98 of 110 | 103 or more, or below 66 |
| C4 | Average time for one coding attempt | Less than 60 s, because it does not think first (Qwen 4 126 s, Glimmer 186 s) | 100 s or more |

### Control for the seventh test (written 2026-12-24, after the scores and before the control)

The scores were lower than all my predictions: code 10 of 36, ten projects 3 of 20, LangGraph 59 of 110. The model repeated the same tool call many times, which can be a fault of the
file, the engine or the connection. Checked first: the sampler settings are the ones that Qwen recommends; samples from 7 of the 48 layers agree with the original weights (exact for the
full-precision parts, 7% rounding in the 4-bit parts); GPU and CPU give almost the same probabilities; the prompt of Ollama differs from Qwen's own template only in spaces, one blank line and an empty list.

The control uses the same file, tests and sampler settings, but not the Ollama layer: `llama-server` with Qwen's own chat template and the tool-call parser of llama.cpp.

| # | Test | Expectation | The connection is the cause if |
|---|---|---|---|
| K1 | Ten projects, 2 attempts | 2 to 7 of 20 | 9 or more |
| K2 | LangGraph, 11 scenarios, 10 attempts | 50 to 75 of 110 | 85 or more |

The published result stays the Ollama one, as for the other two models, unless the connection is the cause.

### Qwen 4 without thinking (written 2026-12-24, before its first request)

Qwen3-Coder-Next cannot think before it answers, and the other two models did. To separate the model from the thinking, Qwen 4 does the same code and project tests with its thinking switched off.
Glimmer is not in this comparison, because Ollama does not switch off its thinking.

| # | Test | Expectation | Counts against it |
|---|---|---|---|
| Q1 | The 12 coding tasks, 3 attempts, Qwen 4 without thinking | 8 to 17 of 36: below its 21 with thinking, near the 10 of Qwen3-Coder-Next | 21 or more, or 5 or fewer |
| Q2 | Ten projects, 2 attempts, Qwen 4 without thinking | 3 to 8 of 20 | 10 or more, or 1 or fewer |

### Outcomes of the seventh test and its controls (written 2026-12-24, after the tests)

| # | Outcome |
|---|---|
| C1 | **Wrong**, too high: 10 of 36. By task 31 points behind Qwen 4 (interval 6 to 56) and 69 behind Glimmer (44 to 92) |
| C2 | **Wrong**, too high: 3 of 20. By project 30 points behind Qwen 4 (5 to 55) and 70 behind Glimmer (50 to 90) |
| C3 | **Wrong**, too high: 59 of 110 on the strict check. With any final line, 93 of 110 (Qwen 4 100, Glimmer 107) |
| C4 | Yes: 18 s |
| K1 | As expected: 2 of 20 without the Ollama layer. The connection is not the cause |
| K2 | As expected: 62 of 110 without the Ollama layer (94 with any final line). The connection is not the cause |
| Q1 | Yes, at the top of the range: Qwen 4 without thinking solved 17 of 36, in 15 s on average. 19 points ahead of Qwen3-Coder-Next (3 to 39, clear) and 11 behind Qwen 4 with thinking (-19 to 39, not clear) |
| Q2 | Yes: 7 of 20. 20 points ahead of Qwen3-Coder-Next (0 to 40, not clear) and 10 behind Qwen 4 with thinking (-10 to 35, not clear) |
