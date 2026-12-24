"""Compile model code and run it on the task's cases, sandboxed and under limits.

Sandbox: macOS sandbox-exec, for the compile and for every run. The profile denies all network
access, denies file writes outside the build or case temp dir, and denies file reads outside the
system and toolchain paths and that temp dir (so a program cannot read the expected outputs, the
task files or anything in the home folder, and the compiler cannot #include them). The compiler
is the one `clang++` resolves to (xcrun, outside the sandbox), with SDKROOT set; the command told to
the models is unchanged. Every compile and run gets a minimal environment (PATH, HOME = the temp
dir, TMPDIR, LANG). Saved and model-visible diagnostics have the home path and username redacted.
Memory: max RSS from /usr/bin/time -l. Time: `real` from /usr/bin/time, with a hard kill of the
process group. C++ only.
"""
import getpass
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time

import core

COMPILE_TIMEOUT_S = 180
CPP_FLAGS = ["-std=c++20", "-O2"]
CPP_SAN_FLAGS = ["-std=c++20", "-O2", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
SAN_TIME_FACTOR = 5.0
# Sanitizer runs get mem_mb x SAN_MEM_FACTOR + SAN_MEM_EXTRA_MB: ASan's redzones and shadow memory
# roughly double to triple a program's footprint, and its quarantine of freed memory can hold up to
# 256 MB by default on 64-bit (quarantine_size_mb).
SAN_MEM_FACTOR = 3.0
SAN_MEM_EXTRA_MB = 256
MAX_OUTPUT_BYTES = 64 << 20
SANDBOX_AVAILABLE = shutil.which("sandbox-exec") is not None
REPAIR_HEAD_CHARS = core.REPAIR_CLIP_CHARS
LOG_TAIL_CHARS = 20000
MINIMAL_PATH = "/usr/bin:/bin"

_gen_lock = threading.Lock()
_gen_state = {}


class TaskPrepError(RuntimeError):
    """The task's cases could not be prepared or are incomplete: a harness fault, never a model's zero."""


def _tail(s, n=4000):
    return s if len(s) <= n else "...[truncated]...\n" + s[-n:]


# ---------------------------------------------------------------- redaction, environment, toolchain

def _redactions():
    home = os.path.expanduser("~")
    pairs = []
    for h in sorted({home, os.path.realpath(home)}, key=len, reverse=True):
        if h and h != "/":
            pairs.append((h, "~"))
    try:
        user = getpass.getuser()
    except Exception:
        user = None
    return pairs, (user if user and len(user) >= 3 else None)


def redact(text):
    """Home path -> ~, then any remaining username -> <user>."""
    if not text:
        return text
    pairs, user = _redactions()
    for old, new in pairs:
        text = text.replace(old, new)
    if user:
        text = text.replace(user, "<user>")
    return text


def tool_env(home):
    """The whole environment a compile or run gets."""
    return {"PATH": MINIMAL_PATH, "HOME": home, "TMPDIR": home.rstrip("/") + "/", "LANG": "en_US.UTF-8"}


_toolchain = None


def toolchain():
    """{cxx, sdk, read_paths}: the compiler `clang++` resolves to, its SDK, and the paths it reads."""
    global _toolchain
    if _toolchain is None:
        tc = {"cxx": "clang++", "sdk": None, "read_paths": []}
        try:
            cxx = subprocess.run(["xcrun", "-f", "clang++"], capture_output=True, text=True, timeout=60).stdout.strip()
            sdk = subprocess.run(["xcrun", "--show-sdk-path"], capture_output=True, text=True, timeout=60).stdout.strip()
            dev = subprocess.run(["xcode-select", "-p"], capture_output=True, text=True, timeout=60).stdout.strip()
            if cxx and os.path.isfile(cxx):
                tc["cxx"] = cxx
                tc["sdk"] = sdk or None
                root = cxx
                for _ in range(3):  # .../usr/bin/clang++ -> the toolchain root
                    root = os.path.dirname(root)
                paths = [root, sdk, dev]
                tc["read_paths"] = sorted({os.path.realpath(x) for x in paths if x} | {x for x in paths if x})
        except (OSError, subprocess.SubprocessError):
            pass
        _toolchain = tc
    return _toolchain


SYSTEM_READ_PATHS = ["/usr", "/System", "/Library/Developer", "/private/var/db/dyld",
                     "/private/var/db/timezone", "/private/var/select", "/dev"]
SYSTEM_READ_LITERALS = ["/", "/private/etc/localtime", "/private/var/db/xcode_select_link"]


def _q(path):
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _profile(workdir, read_paths=()):
    """Deny network; writes only in workdir; reads only system and toolchain paths, workdir and read_paths.
    File metadata (stat) stays readable everywhere so path lookups work."""
    p = os.path.join(workdir, ".sandbox.sb")
    real = os.path.realpath(workdir)
    reads = SYSTEM_READ_PATHS + toolchain()["read_paths"] + [real] + [os.path.realpath(x) for x in read_paths]
    with open(p, "w") as f:
        f.write(
            "(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n"
            f"(allow file-write* (subpath {_q(real)}) (literal \"/dev/null\") (literal \"/dev/stdout\") "
            '(literal "/dev/stderr") (literal "/dev/tty") (regex #"^/dev/fd/"))\n'
            "(deny file-read*)\n(allow file-read-metadata)\n"
            "(allow file-read* " + " ".join(f"(subpath {_q(x)})" for x in dict.fromkeys(reads)) + " "
            + " ".join(f"(literal {_q(x)})" for x in SYSTEM_READ_LITERALS) + ")\n"
        )
    return p


def _sandboxed(cmd, workdir, read_paths=()):
    return (["sandbox-exec", "-f", _profile(workdir, read_paths)] + cmd) if SANDBOX_AVAILABLE else cmd


# ---------------------------------------------------------------- compile

def _run(cmd, cwd, timeout, env=None):
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        rc = p.returncode
        tail = ""
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, 9)
        except ProcessLookupError:
            pass
        out, _ = p.communicate()
        rc, tail = -999, f"\n[compile timed out after {timeout}s]"
    return rc, (out or b"").decode("utf-8", "replace") + tail, time.monotonic() - t0


def _compile_one(flags, out_name, build_dir, lang):
    tc = toolchain()
    env = tool_env(os.path.realpath(build_dir))
    if tc["sdk"]:
        env["SDKROOT"] = tc["sdk"]
    cmd = _sandboxed([tc["cxx"], *flags, core.SOURCE_FILE[lang], "-o", out_name], build_dir)
    return _run(cmd, build_dir, COMPILE_TIMEOUT_S, env)


def compile_source(code, lang, build_dir, sanitize=False):
    """Returns {ok, stderr (20,000-char log tail), stderr_head (first 4,000 chars, for the repair prompt),
    seconds, binary, san_binary, command, compiler}. Both stderr fields are redacted."""
    os.makedirs(build_dir, exist_ok=True)
    src = os.path.join(build_dir, core.SOURCE_FILE[lang])
    with open(src, "w") as f:
        f.write(code)
    res = {"ok": False, "stderr": "", "stderr_head": "", "seconds": 0.0, "binary": None, "san_binary": None}
    out = os.path.join(build_dir, "main")
    # Relative names, run inside build_dir: the compiler output goes to the model in the repair turn.
    rc, err, secs = _compile_one(CPP_FLAGS, "main", build_dir, lang)
    err = redact(err)
    res.update(stderr=_tail(err, LOG_TAIL_CHARS), stderr_head=err[:REPAIR_HEAD_CHARS], seconds=secs,
               command="clang++ " + " ".join(CPP_FLAGS) + " main.cpp -o main", compiler=redact(toolchain()["cxx"]))
    if rc != 0:
        return res
    res.update(ok=True, binary=out)
    if sanitize:
        san = os.path.join(build_dir, "main_san")
        rc2, err2, secs2 = _compile_one(CPP_SAN_FLAGS, "main_san", build_dir, lang)
        res["seconds"] += secs2
        if rc2 == 0:
            res["san_binary"] = san
        else:
            res["san_stderr"] = _tail(redact(err2), 4000)
    return res


# ---------------------------------------------------------------- run

_REAL = re.compile(r"^\s*([\d.]+)\s+real\s+([\d.]+)\s+user", re.M)
_RSS = re.compile(r"^\s*(\d+)\s+maximum resident set size", re.M)


def run_case(binary, lang, in_path, out_path, limits, compare_mode, checker=None,
             sanitized=False, work_base=None):
    """Run one case. Returns {pass, reason, time_s, rss_mb, exit_code, killed, time_limit_s, mem_limit_mb,
    stderr_tail}. A completed run's output is always checked: wrong output is wrong_answer even when the
    run was also slow; time_limit means killed at the hard limit, or correct but over the limit."""
    time_s = float(limits["time_s"]) * (SAN_TIME_FACTOR if sanitized else 1.0)
    mem_mb = float(limits["mem_mb"])
    if sanitized:
        mem_mb = mem_mb * SAN_MEM_FACTOR + SAN_MEM_EXTRA_MB
    workdir = os.path.realpath(tempfile.mkdtemp(prefix="case_", dir=work_base))
    try:
        # Run the binary in place: a fresh copy pays macOS's first-exec scan (~0.1-0.2 s) on every run.
        cmd = _sandboxed(["/usr/bin/time", "-l", binary], workdir, [os.path.dirname(binary)])
        env = tool_env(workdir)
        if sanitized:
            env["ASAN_OPTIONS"] = "detect_leaks=0:halt_on_error=1"
            env["UBSAN_OPTIONS"] = "halt_on_error=1:print_stacktrace=1"
        out_file = os.path.join(workdir, "stdout.txt")
        err_file = os.path.join(workdir, "stderr.txt")
        hard = time_s * 1.5 + 1.0
        killed = False
        t0 = time.monotonic()
        with open(in_path, "rb") as fin, open(out_file, "wb") as fout, open(err_file, "wb") as ferr:
            p = subprocess.Popen(cmd, stdin=fin, stdout=fout, stderr=ferr, cwd=workdir, env=env,
                                 start_new_session=True)
            try:
                p.wait(timeout=hard)
            except subprocess.TimeoutExpired:
                killed = True
                try:
                    os.killpg(p.pid, 9)
                except ProcessLookupError:
                    pass
                p.wait()
        wall = time.monotonic() - t0
        with open(err_file, "rb") as f:
            err = f.read().decode("utf-8", "replace")
        m = _REAL.search(err)
        elapsed = float(m.group(1)) if m else wall
        r = _RSS.search(err)
        rss_mb = int(r.group(1)) / (1 << 20) if r else 0.0
        res = {"pass": False, "reason": None, "time_s": round(elapsed, 3), "rss_mb": round(rss_mb, 1),
               "exit_code": p.returncode, "killed": killed, "time_limit_s": time_s, "mem_limit_mb": mem_mb,
               "stderr_tail": redact(_tail(err, 1500))}
        if killed:
            res["reason"] = "time_limit"
            return res
        if sanitized and ("AddressSanitizer" in err or "runtime error" in err
                          or "UndefinedBehaviorSanitizer" in err):
            res["reason"] = "sanitizer"
            return res
        if rss_mb > mem_mb:
            res["reason"] = "memory_limit"
            return res
        if p.returncode != 0:
            res["reason"] = "runtime_error"
            return res
        if os.path.getsize(out_file) > MAX_OUTPUT_BYTES:
            res["reason"] = "output_limit"
            return res
        if compare_mode == "checker":
            c = subprocess.run([checker, in_path, out_path, out_file], capture_output=True, text=True, timeout=120)
            ok = c.returncode == 0
            if not ok:
                res["checker_msg"] = redact(_tail(c.stdout + c.stderr, 500))
        else:
            with open(out_path, encoding="utf-8", errors="replace") as f:
                expected = f.read()
            with open(out_file, encoding="utf-8", errors="replace") as f:
                actual = f.read()
            ok = core.compare(compare_mode, expected, actual)
            if not ok:
                res["actual_head"] = redact(actual[:300])
        if not ok:
            res["reason"] = "wrong_answer"
        elif elapsed > time_s:
            res["reason"] = "time_limit"
        else:
            res["pass"], res["reason"] = True, "pass"
        return res
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def ensure_generated(task):
    """Prepare the task's cases once per process: run gen.sh if any group is missing or any case is
    unpaired, then require every .in to have its .out and every declared/generated group to have cases.
    Returns a log message or None. Raises TaskPrepError (remembered for the task) when the cases cannot
    be trusted: that is a harness fault for the task's samples, not a score."""
    with _gen_lock:
        state = _gen_state.get(task["dir"])
        if state is None:
            state = {"error": None, "msg": None}
            gen = os.path.join(task["dir"], "gen.sh")
            problems = core.case_problems(task)
            if problems and os.path.isfile(gen):
                try:
                    p = subprocess.run(["bash", "gen.sh"], cwd=task["dir"], capture_output=True, text=True,
                                       timeout=1800)
                    rc, out = p.returncode, p.stdout + p.stderr
                except subprocess.TimeoutExpired:
                    rc, out = "timeout", ""
                state["msg"] = f"gen.sh for {task['id']} ({'; '.join(problems[:5])}): exit {rc}"
                if rc != 0:
                    state["error"] = state["msg"] + "\n" + redact(_tail(out, 2000))
                problems = core.case_problems(task)
            if state["error"] is None and problems:
                state["error"] = f"cases for {task['id']} are incomplete: " + "; ".join(problems[:10])
            _gen_state[task["dir"]] = state
            msg = state["msg"]
        else:
            msg = None
    if state["error"]:
        raise TaskPrepError(state["error"])
    return msg


TIMED_RUNS = 3


def _run_timed(binary, lang, ip, op, limits, compare_mode, checker, work_base, timed):
    """Timed cases run 3 times and the fastest run decides the time verdict. Every run's output is
    checked: a wrong answer, crash or memory overrun on any run is the verdict. Only a run really killed
    at the hard timeout (1.5x limit + 1 s) stops the re-runs."""
    if not timed:
        return run_case(binary, lang, ip, op, limits, compare_mode, checker, work_base=work_base)
    runs = []
    skipped = None
    for _ in range(TIMED_RUNS):
        r = run_case(binary, lang, ip, op, limits, compare_mode, checker, work_base=work_base)
        runs.append(r)
        if r["reason"] not in ("pass", "time_limit"):
            r["runs_time_s"] = [x["time_s"] for x in runs]
            return r
        if r["killed"]:
            skipped = "hard_timeout"
            break
    best = min(runs, key=lambda x: x["time_s"])
    best["runs_time_s"] = [x["time_s"] for x in runs]
    if skipped:
        best["reruns_skipped"] = skipped
    return best


def warm_up(binary, work_base=None):
    """Execute once with empty input (sandboxed, 5 s cap, output ignored) so macOS's first-exec scan
    of a new binary is not counted in any timed run."""
    if not binary:
        return
    workdir = os.path.realpath(tempfile.mkdtemp(prefix="warm_", dir=work_base))
    try:
        cmd = _sandboxed([binary], workdir, [os.path.dirname(binary)])
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             cwd=workdir, env=tool_env(workdir), start_new_session=True)
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, 9)
            p.wait()
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def run_groups(task, lang, build, work_base=None):
    """Run every group; a group stops at its first failing case. Returns (groups, group_pass).
    Raises TaskPrepError if the task's cases are incomplete."""
    ensure_generated(task)
    warm_up(build.get("binary"), work_base)
    warm_up(build.get("san_binary"), work_base)
    cases = core.list_cases(task)
    limits = task["limits"][lang]
    checker = os.path.join(task["dir"], "checker") if task.get("compare") == "checker" else None
    sanitize = bool(task.get("cpp_sanitize"))
    generated = set(task.get("generated") or [])  # TASK_FORMAT: the sanitizer build runs non-generated groups only
    timed = set(task.get("timed_groups") or list((task.get("groups") or {}).keys()) + list(cases.keys()))
    groups, group_pass = {}, {}
    for g in list((task.get("groups") or {}).keys()) + [g for g in cases if g not in (task.get("groups") or {})]:
        glist = cases.get(g, [])
        results, ok = [], bool(glist)
        for name, ip, op in glist:
            r = _run_timed(build["binary"], lang, ip, op, limits, task.get("compare", "exact"), checker,
                           work_base, timed=g in timed)
            if r["pass"] and sanitize and g not in generated:
                if build.get("san_binary"):
                    rs = run_case(build["san_binary"], lang, ip, op, limits, task.get("compare", "exact"),
                                  checker, sanitized=True, work_base=work_base)
                    r["sanitized"] = {k: rs[k] for k in ("pass", "reason", "time_s")}
                    if not rs["pass"]:
                        r["pass"], r["reason"] = False, "sanitizer" if rs["reason"] == "sanitizer" else "sanitized_" + rs["reason"]
                        r["stderr_tail"] = rs["stderr_tail"]
                else:
                    r["pass"], r["reason"] = False, "sanitizer_build_failed"
            r["name"] = name
            results.append(r)
            if not r["pass"]:
                ok = False
                skipped = [n for n, _, _ in glist[len(results):]]
                if skipped:
                    results.append({"skipped_after_failure": skipped})
                break
        if not glist:
            results.append({"error": "no cases found for this group"})
        groups[g] = {"pass": ok, "weight": (task.get("groups") or {}).get(g, 1), "cases": results}
        group_pass[g] = ok
    return groups, group_pass
