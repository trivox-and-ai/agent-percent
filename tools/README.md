# `tools/` — scripts instead of context

What is deterministic is a script here, and the agent sees a one-line result (`docs/token-budget.md`, rule 1).
Each tool has `--help` and a `--self-test`.

- `board.py`: create, move, rank, validate and export tickets. Commands: `board/README.md`.
- `check_private.py`: refuses files, commits and texts that would publish something private, such as an address, a
  credential, a home path or a phone number. Run `python3 tools/check_private.py install` once in every clone that
  commits. It also creates the maintainer's private list, outside the repository: names, streets and other values that
  have no form to recognise. CI checks every pull request for all kinds but that list, which it never gets.
  One exception exists: eleven general network values pass in `infra/worker/install-worker.sh` and nowhere else. Only the
  maintainer widens it, and every later change of that script is read whole by the compliance agent for personal details
  (`docs/decisions/2026-12-22-worker-script-ipv6-ranges.md`, which supersedes in part
  `docs/decisions/2026-12-21-worker-script-address-exception.md`). An installed copy from before the exception refuses
  the script, in a commit, a merge or a push: run `install` again. `tests/seen_to_fail_private_exception.py` puts each
  broken version of the exception into a copy and sees the tests fail (run by hand, a few minutes).
  An IPv6 address with only two colons is refused unless it lies in the first eighth of the IPv6 space, which no network
  gives to a host and where every slice with a step falls (AP-67); one followed directly by a colon is judged without
  that colon. An installed copy from before AP-67 does not see the two-colon forms and fails open: run
  `install` again; CI checks every pull request with the current copy. `tests/seen_to_fail_private_short_ipv6.py` sees
  each broken version of that rule fail (run by hand, a few minutes).
  An IPv6 address directly after the colon of a key (a word, a quote, a bracket or white space, a colon, then the
  address with no space) is judged as if a space stood there (AP-72); a copy installed before AP-72 fails open for it.
  Three such forms are still not found, and the compliance agent reads for them: after a key of one to four hex digits
  when key and address together do not parse (such a key cannot be told from a group of an address, and starting after
  it would refuse the tails of hex dumps); after a key and two colons (refusing it would refuse namespace paths of
  hex-letter names in C++ or Rust); and an address followed directly by a colon and a word (a match may not end before
  a colon that a word follows). `tests/seen_to_fail_private_after_colon.py` sees each broken version of that rule fail,
  and each refusal case fail with the check of the ref `base` (run by hand, a few minutes).
- `devstate.py`: the development system's state for the page and the Agentic Lab (AP-25). `begin <KEY> <stage> <role>`
  before a stage agent starts and `end <KEY> <stage>` after it (a run record of that stage also ends it); both only
  mark, and the page shows a mark at the next export. `export` writes `dev-state.json` into its markers folder (the
  user's state folder, `agent-percent-dev`, or `AGENT_PERCENT_DEV_STATE`), which the page reads at `/dev-state` (AP-82).
  It only reads the show's story, and writes nothing into the show's results folder. The file says whether
  development works (which agent, ticket and stage, the next steps and the expected one), rests, waits for tokens or is
  not known, lists every agent, and carries the monitor's alarm lines. Only enums, keys, times, fixed sentences and
  checked text reach the file; its output is fixed words. It runs from the show's own checkout of `main`, like the
  monitor, as a user timer every 20 s (`infra/prod-server/agent-percent-devstate.{service,timer}`, installed and
  switched on by the deploy since AP-77). It reads the development repository, the sessions' work folder and the page's
  host name from a drop-in of its unit that nobody prints; without it the page says the state is not known. To stop it
  for good: `systemctl --user disable --now agent-percent-devstate.timer`, until a `deploy install` by hand switches it
  on again (`infra/prod-server/README.md`, "The development state"). A refused or failing `begin` or `end` never stops a stage.
  `tests/seen_to_fail_devstate_place.py` sees each broken version of AP-82 fail (run by hand, a few minutes; it needs
  the ref `base`).
- `check_ci_tests.py`: CI accounts for every committed test file (AP-62). Every tracked `test_*.py` must be run by
  `.github/workflows/ci.yml` or listed with a reason in `.github/ci-not-run.txt`. It is an allow-list of one shape: a
  test counts only when its command is the whole one-line `run:` value of its own step (`python3 [-B] <path>`, the
  `unittest discover -s <folder> -p <name>` form or a tool's `--self-test`), in a job with only `runs-on:`,
  `timeout-minutes:` and `steps:` (no `needs:`), whose every step is a bare checkout or such a one-line `python3` run,
  in a workflow that runs on every pull request and every push to `main`. It does not count a test inside a multi-line
  `run: |` or `run: >` block, whatever the shell does around it: such a block that names a test fails the check, as
  does a `continue-on-error:`, `if:` or `shell:` key anywhere. It does not judge what the repository's own code does
  when a step runs it. `--table` prints each test file and the job and step that run it. Adding an entry to the
  not-run list loosens a gate and needs the admin dialogue. It has no `--self-test`: CI runs its tests
  (`tests/test_check_ci_tests.py`) by name. `tests/seen_to_fail_ci_tests.py` puts each broken version of its plan into
  a copy of the tree, and the round-1 checker of commit 95c0f98 against each case it let through, and sees the tests
  fail (run by hand, a few minutes; it needs the repository's history).
- `.claude/hooks/usage_guard.py`, not a tool to call: stops every session at 80% of a plan limit. Its file explains the two
  settings. `merge_email.py` beside it checks merges, and `private_data.py` checks every text that `gh` sends.

Tests are in `tests/`. `python3 -m unittest discover -s tools/tests` takes about 130 to 260 s on the shared server, longer
than a tool call's 120 s foreground limit: run it in the background. Planned: `runlog.py` (AP-3).
