# Local model tests: Muse Glimmer 1.5 and Qwen 4 on a Mac

These are the tests behind my article *Meta's New Model Glimmer Beat Alibaba's Qwen 4 at Coding, 35 to 21* on [suhailmughal.com](https://www.suhailmughal.com). They compare two free AI models that run on one Mac: Muse Glimmer 1.5 (30B) from Meta and Qwen 4 (35B-A3B) from Alibaba. The repository has the requests, the held-out tests, the answer keys, the answers of the models and the predictions.

I used AI to design and run the tests. Claude Opus 5.6, in Claude Code, wrote the programs, the claims and most of the tests. OpenAI Codex labeled the hard claims and the 10 clinical abstracts without the answer keys.

## Results

| Test | Thinking | Glimmer | Qwen 4 | Files |
|---|---|---|---|---|
| Code, 12 tasks, 3 attempts each | high | 35 of 36 | 21 of 36 | `codebench.py`, `pytasks/`, `vendor_cpp/tasks/` |
| Code, 12 tasks, 3 attempts each | xhigh | 32 of 36 | 24 of 36 | the same |
| Five more C++ tasks, 3 attempts each | high | 14 of 15 | not tested | `everyday.py`, `vendor_cpp/tasks2/` |
| PubMed index, 105 abstracts (0 to 1) | low | 0.728 | 0.724 | `metadata.py` |
| PubMed index, 105 abstracts (0 to 1) | high | 0.747 | 0.727 | `metadata.py` |
| Drugs, conditions and patients, 10 abstracts, 3 attempts each | low | 177 of 180 | 175 of 180 | `roles.py` |
| PubMed index through DSPy (0 to 1) | low | 0.734 | 0.710 | `dspy_bench.py` |
| Plain-language summaries, 100 articles (0 to 1) | low | 0.688 | 0.639 | `dspy_bench.py` |
| arXiv: subject category, 60 papers | low | 47 of 60 | 43 of 60 | `ai_papers.py` |
| arXiv: hard claims | low and high | 35 of 35 | 35 of 35 | `ai_papers.py` |
| Logic and statistics | high | 42 of 42 | 40 of 42 | `qa.py` |
| Exam questions (MMLU-Pro), 120 | low | 85.8% | 87.5% | `qa.py` |
| LangGraph agent, 11 scenarios, 10 attempts each | low | 107 of 110 | 75 of 110 | `langgraph_test/agent_bench.py` |
| Coding agent, 6 easier projects, 2 attempts each | high | 12 of 12 | 9 of 12 | `overnight/agentfix.py` |
| Coding agent, 4 harder projects, 2 attempts each | high | 5 of 8 | 0 of 8 | `overnight/agentfix.py` |
| Long documents (5,000 to 25,000 tokens), 72 questions | low | 66 of 72 | 66 of 72 | `overnight/suites.py` |
| One document of about 60,000 tokens, 12 questions | low | 9 of 12 | 10 of 12 | `overnight/suites.py` |
| Puzzles, 3 levels, 81 items | low | 70 of 81 | 70 of 81 | `overnight/suites.py` |
| Puzzles, levels 2 and 3, 54 items | high | 53 of 54 | 51 of 54 | `overnight/suites.py` |
| SQL, 24 questions, 2 attempts each | low | 46 of 48 | 44 of 48 | `overnight/suites.py` |
| Instructions with exact rules, 26, 3 attempts each | low | 72 of 78 | 72 of 78 | `overnight/suites.py` |
| Texts with traps, 20, 3 attempts each | low | 60 of 60 | 59 of 60 | `overnight/suites.py` |
| Images, 30, 2 attempts each | low | 57 of 60 | 58 of 60 | `overnight/suites.py` |

The tests in `overnight/` ran in the night of 23 to 24 December 2026. In the harder projects of the coding agent, five attempts ended early because the model wrote a tool call with broken syntax (Qwen 4: 4, Glimmer: 1). They were repeated with two more tries after such an error: Qwen 4 passed 1 of 4 and Glimmer 1 of 1. The table has the first result.

### The 18 comparisons in the article

A result is a tie when the 95% confidence interval of the difference includes zero.

- **Glimmer ahead (6):** code at high thinking, code at xhigh thinking, the ten projects of the coding agent, the PubMed index at high thinking (narrow), the PubMed index through DSPy (narrow), and plain-language summaries.
- **Ties (12):** the PubMed index at low thinking, drugs and conditions and patients, arXiv categories, arXiv claims, long documents, logic and statistics, the 54 more difficult puzzles, exam questions, SQL, instructions with exact rules, texts with traps, and images.
- **Not in the count:** LangGraph, because the result depended on the LangGraph connector and on the format of the last line, and the single document of about 60,000 tokens, because it had only 12 questions.

### Qwen3-Coder-Next, and Qwen 4 without thinking

Tested on 24 December 2026. Qwen3-Coder-Next (`qwen3-coder-next:q4_K_M`, 52 GB) was made for coding agents and has no thinking mode, so Qwen 4 did the same tests with its thinking switched off.

| Test | Glimmer, high | Qwen 4, high | Qwen 4, off | Qwen3-Coder-Next | The same, without Ollama |
|---|---|---|---|---|---|
| Code, 12 tasks, 3 attempts each | 35 of 36 | 21 of 36 | 17 of 36 | 10 of 36 | not run |
| Coding agent, 10 projects, 2 attempts each | 17 of 20 | 9 of 20 | 7 of 20 | 3 of 20 | 2 of 20 |

In LangGraph, with Glimmer and Qwen 4 at low thinking, Qwen3-Coder-Next passed the strict check in 59 of 110 attempts (62 without Ollama) and gave the correct result with any final line in 93 (Qwen 4: 100, Glimmer: 107). `overnight/score_coder.py` calculates these numbers, and `overnight/coder_native.sh` is the test without Ollama.

The article explains each result and its limits. `PREDICTIONS.md` has the predictions, the rule for a winner, the changes during the tests, and the outcomes. The predictions were written before each test, but this repository was made later, so its history does not prove the dates.

## See the scores again

You do not need a model for this step. The answers are in `results/`.

```
uv sync
uv run python score.py
uv run python roles.py score
uv run python overnight/suites.py score
uv run python overnight/score_coder.py
```

## Planning test

`planning/` has two tests of planning, at high thinking and without tools. They also include Claude Opus 5.6, Claude Sonnet 5.6 and OpenAI Codex.

| Test | Glimmer | Qwen 4 | Sonnet 5.6 | Opus 5.6 | Codex |
|---|---|---|---|---|---|
| Plan for a software project, average score of two plans and two judges | 48% | 45% | 84% | 85% | 74% |
| Five schedules with fixed rules, limit of 32,000 tokens for the local models | 3 of 5 | 2 of 5 | 5 of 5 | 5 of 5 | 5 of 5 |

- **Project plan:** `challenge.md` is the request, and `RUBRIC.md` has the 16 points and the predictions, which were written first. The judges, new sessions of Claude Opus 5.6 and OpenAI Codex, saw one plan at a time without a name (`judged/`).
- **Schedules:** a solver found the best answer for each problem, and a program checked each plan against the rules. One problem has no solution, and the correct answer is to say so. The schedules that ended at the token limit ran again with 64,000 tokens and a larger context (`results64/`). Glimmer then solved both of its two, for 5 of 5 in total. Qwen 4 solved one of its three, for 3 of 5, and reached the limit again on the other two.

## Run the tests again

You need a Mac with enough memory for the models (33 GB and 43 GB in my test), [Ollama](https://ollama.com) and [uv](https://docs.astral.sh/uv/). I used Ollama 0.40.25 with a context of 49,152 tokens (131,072 for the document of about 60,000 tokens).

```
ollama pull muse-glimmer-1.5:30b-nvfp4
ollama pull qwen4:35b-a3b
uv run python fetch_texts.py
mv results results-published
uv run python metadata.py glimmer low
uv run python roles.py glimmer 3
```

- **C++ tasks:** the large test files are in a separate download. Get `large-cases.tar.gz` from the Releases page, and extract it in the main folder.
- **The code tests run programs that a model wrote.** The graders use the macOS sandbox, but examine them before you run them.
- **LangGraph:** first install `langgraph`, `langchain-ollama` and `langchain-openai` (`uv pip install ...`). Then use `ROUTE=openai`. With `ChatOllama`, Glimmer fails when it uses a tool, because the ID of the tool call is lost.

## What is not here

- **The abstracts.** They belong to their authors and publishers. `fetch_texts.py` gets them from PubMed and arXiv.
- **The questions of MMLU-Pro and SimpleQA Verified.** The files have only the IDs and the correct answers.
- **The articles and the scoring program of the summary test,** which are from an earlier project. `results/summary_scores.json` has the score of each summary.
- **The thinking text of the models,** because it quotes the abstracts. For the claims and the exam questions, only the final answer is here.

## License

The code and the tests have the MIT License. The MeSH list is from the US National Library of Medicine.
