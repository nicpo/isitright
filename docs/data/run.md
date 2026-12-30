# Run a data analysis audit

Start with [a task directory](../data.md#a-task) and the Python your agent ran on the original files. Save that program first so you can check the calculation offline. If you also want to see whether the agent would choose a different calculation, [connect the agent](#test-the-agent-on-the-changed-files).

## A recorded program

Save one object per line in `programs.jsonl`. The first record from the [orders walkthrough](../get-started/data.md) is shown expanded so you can see how the code, returned answer and source fit together. The copy button puts it on one line.

```json title="programs.jsonl"
{
  "format": "isitright-recorded-program",
  "version": "0.6",
  "task_id": "orders",
  "program_id": "run-1",
  "code": "import pandas as pd\ndf = pd.read_csv('orders.csv')\nnorth = df[df['region'] == 'north']\nresult = {'north_mean': round(float(north['amount'].sum() / len(north)), 2)}\n",
  "answer": {
    "text": "@north_mean[23.33]",
    "source": "agent"
  },
  "source": {
    "kind": "constructed_stand_in",
    "agent": "written by hand for the quick start",
    "model": "",
    "note": "a stand-in: no agent produced it",
    "library_versions": {},
    "captured_at": "2026-11-13T00:00:00+0000"
  }
}
```

The `code` field contains everything the agent executed, in order. The program runs with its working directory set to a temporary directory that holds the task's files under their original names. Its answer is the last argument of `final_answer(...)` (the host provides that function, so smolagents code runs as it is), else the variable `result` (the PandasAI convention), else standard output. A mapping of named answers can be printed as `@name[value]` pairs, the form the InfiAgent-DABench questions use. A program that was not produced by an agent must say `"kind": "constructed_stand_in"`.

A program is replayed only if it reads only the task's files, uses no network and starts no processes (a static scan with `ast`, then an audit hook), gives the same answer twice on the original data, and agrees with the gold program on the original data. Otherwise the case is `UNSUPPORTED` or `INCONCLUSIVE`, with the reason. A narrative answer is `CANNOT_JUDGE`.

**Check that the code recalculates the answer.** Suppose the agent computes a mean, reads it and types `final_answer("@mean[4.61]")`. Replaying that last step will still return 4.61 after the data changes. If all calls to `final_answer` use constants, the audit reports `UNSUPPORTED`. Run the agent live to see how it handles different data.

The check recognizes literals, constant formatted strings and sums of constants. It can miss a constant stored in a variable, so inspect how the program gets its final value.

## The host and what it does not protect

Each run goes to a separate process with a fresh temporary directory, a scrubbed environment (no API keys or other variables are inherited), a wall-clock timeout and a memory limit (see below for how each platform enforces it). Nothing runs in the audit process, and nothing runs without `--trust-code` (`trust_code=True` in the API).

### The memory limit, by platform

`memory_limit_mb` (default 2048; `--memory-mb`) is enforced differently on each platform, and the host's description in the report says which (`memory_enforcement`):

| Platform | `memory_enforcement` | How | Exact? |
|---|---|---|---|
| Windows | `job_object` | A Job Object caps the memory the runner may commit; an allocation over the limit raises `MemoryError` | Yes |
| Linux, macOS, with `psutil` | `rss_watchdog` | The audit process reads the resident memory of the runner every 10 ms and of its descendants every tenth reading (about every 100 ms) and kills the runner's process group above the limit; the runner also watches its own peak as a second line | **Approximate** |
| Linux, without `psutil` | `address_space` | `RLIMIT_AS`, which counts reserved address space, so NumPy or pandas can hit it far below their real use | Yes, but it measures the wrong thing |
| macOS, without `psutil` | `none` | macOS has no `RLIMIT_AS`: a warning says the limit is not enforced; the timeout still is | No limit |

The Windows limit caps the memory one process may commit. The runner puts itself in the Job Object before it runs any program, because a virtualenv's `python.exe` can be a launcher (for example when uv made the environment from a Microsoft Store Python) whose child, the process that runs your code, would not be in a job the audit process creates. If the limit cannot be set the runner exits and the run is reported as an error, never as an unlimited run. A program that exceeds the limit ends with the status `memory`.

`psutil` is part of the `data` extra, so a normal install of the data pack gets the watchdog. The watchdog's limit is **approximate**: a program can pass the limit between two readings, so the runner can use more than the limit before it is stopped. The run is reported with the status `memory` and the resident size that was read. A program stuck in one long C call is stopped by the watchdog, not by the runner's own check. Do not rely on the limit as a security boundary; for untrusted code use a container with a memory cap (`docker run --memory`), which isitright does not set up.

??? note "How far can memory use exceed the limit?"

     `tools/measure_memory.py` stops three programs under a 300 MB limit and reports how far the runner's largest resident size went past it (the largest resident size of the reaped runner, minus the limit). CI runs it on GitHub-hosted runners (Python 3.12, `ubuntu-latest` and `macos-latest` on Apple Silicon), with 5 runs of each program per CI run. The table lists every CI run that finished the step between 2026-11-13 and 2026-12-03; the data is `tests/fixtures/observations/memory_overshoot_ci.json`. Each cell is the median over CI runs of the per-run median, the lowest and highest per-run median in brackets, and the largest single run, in MB: `median (lowest to highest) / largest`.

    *Before* is the first watchdog, which read the runner and its descendants every 50 ms (6 Linux and 3 macOS CI runs). *After* is the current one, which reads the runner every 10 ms and its descendants every tenth reading, about every 100 ms (14 Linux and 13 macOS CI runs).

    | Program | Linux, before | Linux, after | macOS, before | macOS, after |
    |---|---|---|---|---|
    | `bytearray(1.5 GB)`, one call | 51 (40 to 112) / 120 | 8 (4 to 30) / 38 | 676 (146 to 704) / 815 | 222 (10 to 718) / 955 |
    | 1.5 GB in 16 MB chunks | 45 (21 to 106) / 112 | 14 (2 to 35) / 38 | 810 (268 to 868) / 996 | 504 (40 to 938) / 1077 |
    | `numpy.ones` of 1.5 GB | 54 (22 to 178) / 525 | 62 (18 to 146) / 206 | 664 (231 to 771) / 951 | 229 (29 to 742) / 1113 |

    All 540 runs ended with the status `memory`. These are observations on shared runners, not bounds. The spread between CI runs of the same code is as large as the difference between the two settings (the per-run medians on macOS after the change range from 10 to 938 MB), so no improvement factor is claimed. The largest single run on macOS was 1113 MB over the limit. **The memory limit is not a hard cap, and a program that stays under it is not thereby safe.** Windows is not measured: the Job Object refuses an allocation over the limit.

    What is measured is memory the runner allocates itself. Memory held by a descendant is read on every tenth reading only, so a descendant can pass the limit by more than the runner can. The data host blocks a program from starting processes, but a native library can; `tests/test_data_watchdog.py` asserts that memory held by several processes adds up and that every descendant is ended, and asserts nothing about how fast or how far past the limit the watchdog acts.


Compare the available protections below. The first two are built in.

| Mechanism | What it guarantees |
|---|---|
| Resident-memory watchdog (Linux, macOS) | Best effort, after the fact: the program runs until a reading finds the limit passed |
| Windows Job Object | The operating system refuses the allocation; it counts committed memory per process, not resident memory |
| Linux cgroup or a container with a memory cap | The kernel enforces it; isitright does not set this up |

??? note "What happens if the watchdog fails?"

    If the watchdog cannot read the runner's memory, cannot read the memory of a descendant that is still running, cannot list the descendants, cannot open the process or cannot start, or fails, it ends the runner and the run's status is `unsupported`, with the reason in the run's error: a limit that was asked for and cannot be enforced does not run silently without one, and what the watchdog cannot see is not counted as healthy. This does not turn the watchdog into a hard cap. A runner or a descendant that is already gone when it is read holds nothing, and is not a failure. A run in which the watchdog saw the limit passed is a `memory` run even if the runner's reply was already on its way, and a worker whose limit failed or was passed is not used for another run.

By default every run starts a new process (`--reuse 1`). `--reuse N` keeps a process for N runs. That is several times faster, but modules a program imported stay loaded, so one run can affect the next. The report records which was used.

**This is not a sandbox.** An audit hook in the child blocks network connections, new processes, writes outside the working directory and reads of existing files outside it and the Python installation. The hook catches ordinary Python code. Native extensions and `ctypes` get around it. Nothing limits CPU use other than the timeout, disk use inside the directory, or what a program can learn from the machine. On Windows there is no file system or network namespace at all. Run audits of programs you do not trust in a container or a virtual machine with no network.

Results are `NATIVE_ISOLATED`: the real interpreter and libraries in a separate process, with their versions recorded. A frozen replay on a pandas other than the recorded one is stated in the report.

## Commands

For your own files, replace `tasks/orders` with the task directory and `programs.jsonl` with your recording. Start with a frozen audit. The default budget is 300 attempts per program.

```console
isitright data check tasks/orders --programs programs.jsonl --output out --trust-code
```

If you find a disagreement, use the first command below to reproduce it. The second saves the changed CSV, question, reference and expected answer for a regression test.

```console
isitright data replay out/report.json --trust-code
isitright data export out/report.json --output cases
```

### Test the agent on the changed files

Replace `my_module:make_agent` with your [agent factory](#agent-adapters). The example passes one credential by name to the separate agent process and limits the audit to 60 runs. A run can make several paid calls.

```console
isitright data audit tasks/orders \
  --agent my_module:make_agent \
  --programs programs.jsonl \
  --output live \
  --trust-code \
  --pass-env OPENAI_API_KEY \
  --max-runs 60
```

The audit checks the original task first. If the agent already fails it, investigate that failure before choosing `--allow-failing-baseline`. The recorded program helps rank changed datasets and the agent also tries the minimized example. Look for runs in which the agent changed its code.

If an initial run on changed data fails, the [paired test](../concepts/live-agents.md) compares fresh runs on the changed and original files, up to 20 pairs by default. A finding graded `OBSERVED_FAILURE` records a failure. A grade of `RATE_INCREASE` means the test found evidence of a higher failure rate.

??? note "Set the search and spending limits"

    Use `--attempts` for both the frozen search and live candidate generation. The default `--max-worlds` limit is 40. The run rule waits for the larger of `--run-patience` and the share of ranked worlds set by `--run-patience-share` (default 10%). Set the share to zero for a fixed threshold. The `--stratum-patience` rule can stop a group earlier. Skipped worlds appear as `NOT_RUN`.

    Set `--max-seconds` to limit time, or `--max-money` if the agent reports costs. With `--env-file FILE` the runner reads only the names you pass with `--pass-env`. Existing environment values take precedence. A missing name stops the command. Keep the file outside version control and synced folders.

## Long audits: resume and the run cache

A frozen audit of a large table can run for hours. Two flags on `check` keep a crash or a restart from losing it:

```console
isitright data check tasks/177 --programs programs.jsonl --output out/177 --trust-code \
    --attempts 500 --cache cache/
# interrupted? rerun the same command with --resume:
isitright data check tasks/177 --programs programs.jsonl --output out/177 --trust-code \
    --attempts 500 --cache cache/ --resume
```

- **Finished programs are saved** under `out/177/.resume` as each one completes. `--resume` keeps them as they were and audits only the rest. This works without `--cache`.
- `--cache DIR` also keeps each finished host run, keyed by the hash of the code and the fingerprint of the world. The search is deterministic for a seed and a budget, so a resumed program asks for the same worlds in the same order and takes finished runs from the cache instead of running them again. Only the check that two runs on the original data agree is made again, on purpose.
- **Results never depend on the cache.** A hit is a run already made on that exact world; a miss runs the program as usual. A cache file is tied to the host settings (timeout, memory limit, `--reuse`) and the installed packages, and starts afresh when either changes. Runs that ended in a timeout or the memory limit are not stored, because they depend on how loaded the machine was.
- Keep the original settings when using `--resume`. These include `--seed`, `--attempts`, `--depth`, `--findings`, `--timeout`, `--memory-mb`, `--reuse` and the programs file. It refuses otherwise, and refuses a finished audit. To audit with another seed, use a new `--output` without `--resume`. The cache itself is keyed by code and world, not by seed, so a different seed may share a `--cache` directory: worlds both seeds generate come from the cache and the rest run normally. Files are removed as soon as results are saved (a program's runs when its result is saved, the gold runs when the task is done, `.resume` when the report is written), so a completed audit leaves nothing to reuse.
- Programs that ended with an environment problem (`BASELINE_RUN`, `INTERNAL_ERROR`) are not kept, so a resumed audit tries them again. `check` has no wall-time limit.
- For long audits, set the environment variable `PYTHONHASHSEED=0` in the shell that runs `isitright data check`, so that a restarted process generates worlds in the same order (`export PYTHONHASHSEED=0` in bash, `$env:PYTHONHASHSEED = "0"` in PowerShell). Python reads it at startup, so it cannot be set from a config file, and isitright does not read `.env` files. The programs under audit always run with it set to 0 in their own process; this is about the audit process. If the order ever differed, the cache would only miss.

## Agent adapters

`DataAgent.solve(question, directory)` returns the code the agent executed, its answer and its usage. `PandasAIAgent` and `SmolagentsAgent` implement it behind that one method and import their framework only when they run. PandasAI 3 pins `pandas<3` and Python 3.11 or older, so run it in its own environment. Its recorded program starts with a short prelude that defines `execute_sql_query` over DuckDB, so the program replays without PandasAI. A hosted code-execution tool is not supported.

If you use `SmolagentsAgent`, check these details when a replay differs from a live run.

- **Failed steps.** An agent often runs a step that raises an error, reads it and recovers in a later step; the agent's executor keeps what the failed step defined before the error. The steps are joined into one program with a failed step wrapped in `try / except Exception: pass`, so the replay carries on the same way. Without that, the replay stops at the first failed step and the recording does not run on the original data.
- **Imports.** smolagents checks an import part by part, so `"scipy"` alone rejects `scipy.stats` and `"numpy"` alone rejects `numpy.random`. The default list therefore has a `"<name>.*"` entry for `pandas`, `numpy` and `scipy`. The environment that runs the agent needs those libraries installed.
- The `stop` parameter. Newer OpenAI models reject the `stop` parameter that `CodeAgent` sends, so the adapter tells smolagents to drop it for the OpenAI model it builds.
- **Cost.** With `usd_per_million_tokens=(input, output)` the run reports its cost, which `--max-money` needs. `examples/data/dabench/capture.py` takes `--max-money` too and writes its recordings after every run; with a cap, any run that reports no cost stops it, a failed one included.
