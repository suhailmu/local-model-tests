"""Pure logic for the bake-off harness: prompts, code extraction, cost, budget, scoring, planning.

No network and no subprocesses here, so all of it is unit-tested in tests/test_core.py.
"""
import json
import os
import re
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# C++ only (user decision, 2026-12-11). Records keep a "lang" field ("cpp") to match task.json.
LANG_FENCES = {"cpp": {"cpp", "c++", "cc", "cxx", "c"}}
SOURCE_FILE = {"cpp": "main.cpp"}
TOOLCHAIN = ("Apple clang 21, libc++, compiled with `clang++ -std=c++20 -O2`. "
             "Standard library only. No <bits/stdc++.h>, no GNU pb_ds.")


def system_prompt(lang="cpp"):
    """The same system prompt for every model."""
    return (
        "You are an expert C++ programmer. Write the solution in C++.\n"
        "The program reads from standard input and writes to standard output.\n"
        f"Toolchain: {TOOLCHAIN}\n"
        "Reply with exactly one complete source file in one fenced code block (```cpp ... ```). "
        "Do not split the program across several blocks."
    )


def user_prompt(task, lang):
    parts = [task["prompt"].rstrip()]
    extra = (task.get("prompt_lang") or {}).get(lang)
    if extra:
        parts.append(extra.rstrip())
    return "\n\n".join(parts)


_THINK = re.compile(r"<think>.*?</think>", re.S)
_FENCE = re.compile(r"^```[ \t]*([A-Za-z0-9_+#.-]*)[^\n]*\n(.*?)^```[ \t]*$", re.S | re.M)


def strip_think(text):
    return _THINK.sub("", text or "")


def extract_code(text, lang):
    """Last fenced block tagged with the language; else the last untagged block; else None.
    CRLF and lone CR line endings are normalised to LF first."""
    if not text:
        return None
    text = strip_think(text.replace("\r\n", "\n").replace("\r", "\n"))
    tagged, untagged = [], []
    for m in _FENCE.finditer(text):
        tag = m.group(1).strip().lower()
        if tag in LANG_FENCES[lang]:
            tagged.append(m.group(2))
        elif tag == "":
            untagged.append(m.group(2))
    if tagged:
        return tagged[-1]
    if untagged:
        return untagged[-1]
    return None


def compute_cost(usage, model):
    """OpenRouter's reported cost when present, else tokens x the pinned price (USD per 1M)."""
    if not usage:
        return 0.0
    if usage.get("cost") is not None:
        return float(usage["cost"])
    pt = usage.get("prompt_tokens") or 0
    ct = usage.get("completion_tokens") or 0
    return pt * model.get("in", 0) / 1e6 + ct * model.get("out", 0) / 1e6


def worst_case_cost(model, max_tokens, prompt_chars):
    """Upper bound used by the budget guard: every allowed output token, plus ~3 chars per input token."""
    return max_tokens * model.get("out", 0) / 1e6 + (prompt_chars / 3) * model.get("in", 0) / 1e6


class Budget:
    """Thread-safe spend guard. reserve() the worst case before a call, settle() with the actual cost."""

    def __init__(self, limit, spent=0.0):
        self.limit = float(limit)
        self.spent = float(spent)
        self.reserved = 0.0
        self._lock = threading.Lock()

    def reserve(self, amount):
        with self._lock:
            if self.spent + self.reserved + amount > self.limit + 1e-12:
                return False
            self.reserved += amount
            return True

    def settle(self, reserved_amount, actual):
        with self._lock:
            self.reserved = max(0.0, self.reserved - reserved_amount)
            self.spent += actual

    def release(self, reserved_amount):
        with self._lock:
            self.reserved = max(0.0, self.reserved - reserved_amount)


def build_request(model, messages, max_tokens):
    """OpenRouter chat-completions body: provider pinned, fallbacks off, reasoning on, cost reported.
    A model entry's own "reasoning" object (e.g. {"effort": "low"}) replaces the default."""
    return {
        "model": model["id"],
        "messages": messages,
        "max_tokens": max_tokens,
        "reasoning": model.get("reasoning", {"enabled": True}),
        "provider": {"order": [model["provider"]], "allow_fallbacks": False},
        "usage": {"include": True},
    }


def build_local_request(messages, max_tokens, model_alias, thinking=False, sampling=None):
    """llama-server body. thinking=False is the stand-in smoke mode; local arms send thinking=True."""
    body = {"model": model_alias, "messages": messages, "max_tokens": max_tokens}
    if not thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    if sampling:
        body.update(sampling)
    return body


def score_groups(task, group_pass):
    """Weighted share of groups passed. Declared groups with no result count as failed;
    groups found but not declared in task.json get weight 1."""
    weights = dict(task.get("groups") or {})
    for g in group_pass:
        weights.setdefault(g, 1)
    total = sum(weights.values())
    if total <= 0:
        return 0.0
    return sum(w for g, w in weights.items() if group_pass.get(g)) / total


def _norm_lines(s):
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip() for ln in s.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def compare(mode, expected, actual):
    if mode == "tokens":
        return expected.split() == actual.split()
    # "exact": same lines, ignoring trailing spaces, line-ending style and trailing blank lines
    return _norm_lines(expected) == _norm_lines(actual)


def attempt_key(model_key, task_id, lang, repeat):
    return f"{model_key}|{task_id}|{lang}|{repeat}"


def completed_keys(results_path):
    done = set()
    try:
        with open(results_path) as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("status") == "done":
                    done.add(rec["key"])
    except FileNotFoundError:
        pass
    return done


def plan_attempts(models, tasks, repeats, langs=None, only=None):
    """One list per repeat, so repeat 1 runs for every model and prompt before repeat 2."""
    plan = []
    for r in range(1, repeats + 1):
        batch = []
        for task in tasks:
            for lang in task["langs"]:
                if langs and lang not in langs:
                    continue
                if only and (task["id"], lang) not in only:
                    continue
                for model in models:
                    batch.append({"model": model, "task": task, "lang": lang, "repeat": r,
                                  "key": attempt_key(model["key"], task["id"], lang, r)})
        plan.append(batch)
    return plan


def load_config(path=None):
    path = path or os.path.join(ROOT, "models.json")
    with open(path) as f:
        cfg = json.load(f)
    for m in cfg["models"]:
        if "gguf" in m:
            m["gguf"] = os.path.expanduser(m["gguf"])
    return cfg


def load_tasks(tasks_dir, task_filter=None):
    tasks = []
    for name in sorted(os.listdir(tasks_dir)):
        d = os.path.join(tasks_dir, name)
        tj = os.path.join(d, "task.json")
        if not os.path.isfile(tj):
            continue
        with open(tj) as f:
            task = json.load(f)
        task.setdefault("id", name)
        if task_filter and task["id"] not in task_filter:
            continue
        task["dir"] = d
        with open(os.path.join(d, "prompt.md")) as f:
            task["prompt"] = f.read()
        task["prompt_lang"] = {}
        p = os.path.join(d, "prompt_cpp.md")
        if os.path.isfile(p):
            with open(p) as f:
                task["prompt_lang"]["cpp"] = f.read()
        task["langs"] = [lg for lg in task.get("langs", ["cpp"]) if lg == "cpp"]
        task.setdefault("compare", "exact")
        tasks.append(task)
    return tasks


def case_problems(task):
    """Problems that would silently drop or skip cases: an .in without its .out (list_cases skips it),
    an .out without its .in, and a declared or generated group with no cases."""
    problems = []
    cdir = os.path.join(task["dir"], "cases")
    wanted = list(task.get("groups") or {}) + [g for g in task.get("generated") or []
                                                 if g not in (task.get("groups") or {})]
    have = set()
    if os.path.isdir(cdir):
        for g in sorted(os.listdir(cdir)):
            gd = os.path.join(cdir, g)
            if not os.path.isdir(gd):
                continue
            files = set(os.listdir(gd))
            ins = {f[:-3] for f in files if f.endswith(".in")}
            outs = {f[:-4] for f in files if f.endswith(".out")}
            for base in sorted(ins - outs):
                problems.append(f"{g}/{base}.in has no {base}.out")
            for base in sorted(outs - ins):
                problems.append(f"{g}/{base}.out has no {base}.in")
            if ins & outs:
                have.add(g)
    for g in wanted:
        if g not in have:
            problems.append(f"group {g} has no cases")
    return problems


def list_cases(task):
    """{group: [(name, in_path, out_path), ...]} from tasks/<id>/cases/<group>/."""
    groups = {}
    cdir = os.path.join(task["dir"], "cases")
    if not os.path.isdir(cdir):
        return groups
    for g in sorted(os.listdir(cdir)):
        gd = os.path.join(cdir, g)
        if not os.path.isdir(gd):
            continue
        cases = []
        for fn in sorted(os.listdir(gd)):
            if fn.endswith(".in"):
                base = fn[:-3]
                out = os.path.join(gd, base + ".out")
                if os.path.isfile(out):
                    cases.append((base, os.path.join(gd, fn), out))
        if cases:
            groups[g] = cases
    return groups


# ---------------------------------------------------------------- blocks, worst case, failure classes
# Frozen settings (also stated in README.md): repair prompt, 4,000-char clip, repair max_tokens = max_tokens.
REPAIR_CLIP_CHARS = 4000
CHARS_PER_TOKEN_WORST = 3.0
# The client retries 429/502/503/504 up to twice per call. Such responses are normally unbilled, but every
# response's cost is counted (orchestrate.py), so the block guard also reserves this many extra billed calls
# per arm, each priced as the costlier call kind (the repair call).
RETRY_ALLOWANCE_CALLS = 1


def call_worst_case(model, max_tokens, prompt_chars):
    """Input tokens x input price + max_tokens x output price."""
    if model.get("local"):
        return 0.0
    return (prompt_chars / CHARS_PER_TOKEN_WORST) * model.get("in", 0) / 1e6 + max_tokens * model.get("out", 0) / 1e6


def repair_worst_case(model, max_tokens, prompt_chars):
    """The repair call carries the prompt, the model's whole reply (<= max_tokens) and the clipped errors."""
    if model.get("local"):
        return 0.0
    in_tokens = prompt_chars / CHARS_PER_TOKEN_WORST + max_tokens + REPAIR_CLIP_CHARS / CHARS_PER_TOKEN_WORST
    return in_tokens * model.get("in", 0) / 1e6 + max_tokens * model.get("out", 0) / 1e6


def attempt_prompt_chars(att):
    return len(system_prompt(att["lang"])) + len(user_prompt(att["task"], att["lang"]))


def block_worst_case(block, max_tokens):
    """Every arm's first call, one repair call and RETRY_ALLOWANCE_CALLS billed retries per arm."""
    total = 0.0
    for att in block["arms"]:
        pc = attempt_prompt_chars(att)
        call = call_worst_case(att["model"], max_tokens, pc)
        rep = repair_worst_case(att["model"], max_tokens, pc)
        total += call + rep + RETRY_ALLOWANCE_CALLS * max(call, rep)
    return total


def plan_blocks(models, tasks, repeats, langs=None, only=None):
    """A block is one (task, lang, repeat) across all arms. The yardstick arm gets its own block,
    right after the open models' block for the same prompt. Local arms are not in blocks."""
    blocks = []
    api = [m for m in models if not m.get("local")]
    open_m = [m for m in api if not m.get("yardstick")]
    yard = [m for m in api if m.get("yardstick")]
    for r in range(1, repeats + 1):
        for task in tasks:
            for lang in task["langs"]:
                if langs and lang not in langs:
                    continue
                if only and (task["id"], lang) not in only:
                    continue
                for group, yardstick in ((open_m, False), (yard, True)):
                    if not group:
                        continue
                    blocks.append({"repeat": r, "task": task, "lang": lang, "yardstick": yardstick,
                                   "arms": [{"model": m, "task": task, "lang": lang, "repeat": r,
                                             "key": attempt_key(m["key"], task["id"], lang, r)} for m in group]})
    return blocks


# Attempt failure classes (README): one per attempt, the first thing that went wrong.
CASE_REASON_CLASS = {"time_limit": "timeout", "memory_limit": "memory", "sanitizer": "sanitizer",
                     "runtime_error": "runtime-error", "wrong_answer": "wrong-answer",
                     "output_limit": "wrong-answer", "sanitizer_build_failed": "sanitizer"}


def generation_failure(code_found, finish_reason, compile_ok):
    if not code_found:
        return "truncated" if finish_reason == "length" else "no-code-block"
    if not compile_ok:
        return "compile-error"
    return None


def grading_failure(groups):
    """First failing case's class, in group order; None if every group passed."""
    for g in groups.values():
        if g.get("pass"):
            continue
        for c in g.get("cases", []):
            reason = c.get("reason")
            if reason and reason != "pass":
                if reason.startswith("sanitized_"):
                    return "sanitizer"
                return CASE_REASON_CLASS.get(reason, reason)
        return "no-cases"
    return None
