---
ticket: AP-64
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 55216f711e0e0da9e031c74017eac7abdeded262
model: opus
tokens_out: total 124963
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved, with eleven conditions. The design follows the maintainer's guide step by step and proves every item against a
stand-in that cannot reach a real machine. **The heavy-slot proposal is a loosening of the maintainer's decision, not a
reading of it**: the build must not rely on it, a `--heavy` job starts nowhere without the slot until the maintainer
answers, and the builder files the request (condition 1). Compliance's three notes become conditions 1, 3 and 4.

**What the maintainer must do:** answer `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md` when the
builder files it. Nothing waits on it.

## The proposal

`runs/AP-64/12-plan.md` (developer), cleared by `runs/AP-64/13-compliance-plan.md` with three notes. I read with them:
`.claude/rules/RULES.md`, `CLAUDE.md`, the ticket `board/backlog/008-AP-64.md` with its three comments, the Definition
of Done of AP-65, `infra/worker/README.md` (the guide, the contract), the part of `infra/worker/install-worker.sh` that
writes `worker.json` and `ap-worker-info`, `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`,
`2026-12-18-worker-pcs.md`, `2026-12-21-worker-script-address-exception.md`, the decider's part of `docs/workflow.md`,
the first paragraph of `.claude/skills/finish/SKILL.md`, `.claude/agents/tester.md` and `reviewer.md`, the four hooks in
`.claude/hooks/` with `.claude/settings.json`, the head of `tools/check_ci_tests.py`, the `NOTHING` list of
`infra/prod-server/deploy`, `admin/requests/2026-12-22-tester-outside-call.md` and `runs/AP-69/04-plan-decision.md` for
form. No registry file, key, credential or environment file was read; no worker was reached.

## The plan's claims, checked

| Claim | Found |
|---|---|
| `ap-worker-info` prints `worker.json` (several lines) inside one `printf`, with `state.disk_bytes.{size,used,free}`, `mem_available_bytes`, `maintainer_at_desk` | true, `install-worker.sh` lines 225 to 266 |
| `limits.cpus` is an integer of at least 1 | true: the script refuses `--cpus` outside 1 to `nproc` (line 58) |
| `limits.disk` is text such as `200G`; free and size come from `state.disk_bytes` | true |
| `infra/worker/` is in the deploy's `NOTHING` | true, line 107; `.github/`, `docs/`, `STATUS.md`, `infra/README.md` are too, so the planned diff restarts nothing |
| The documentation ranges pass the privacy check | true: `tools/check_private.py` line 53 lists `192.0.2.0/24` and `2001:db8::/32` |
| `ci.yml`'s shape for a counted test job | true as described in `tools/check_ci_tests.py`: checkout, then one plain `python3 -B <path>` |
| "A slow rsync delays the others by up to the idle timeout" | **not true**: `--timeout` bounds idle time only, so a push that trickles has no bound. Acceptable with one to three workers, but it must be written as it is (condition 7) |
| Item 14's row "a worker that answers in a later round takes" a `--heavy` job held for want of the slot | this row asserts the proposal of question 1, so it cannot stand until the maintainer answers (condition 1) |

## Rulings on the open questions

1. **The heavy slot: a loosening; the maintainer decides it.** The decision of 2026-12-16 is the maintainer's and says
   "one heavy job runs at a time", with heavy defined as "anything that starts a container or builds an image", not as
   anything that fills the server. Its revisit line names a separate machine taking heavy jobs off the server as a
   reason to *revisit*, which is the maintainer's to do; a trigger is not an answer. RULES §6 also binds agents: "start
   a browser, a container or a show only when whoever started you said you hold the heavy slot", and an agent that
   submits a job running podman on a worker starts a container. Reading the decision as covering the server only would
   let more heavy work run at once than the maintainer allowed, so it is a loosening under RULES §4, and compliance's
   note 3 says the same. I do not decide it.

   **The plan must not rely on it until answered.** As written, the code already keeps the server's rule exactly for the
   fallback, but item 14's test lets a waiting heavy job go to a worker without the slot: that is the proposal, in code.
   Condition 1 changes it. A light job (one that starts no container and builds no image) holds no slot wherever it runs:
   that is the decision's own definition and needs no answer.

   **What the request asks** (the builder files it as `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`,
   from `docs/templates/human-request.md`, `kind: rule-loosening`, `raised_by: the decider (runs/AP-64/14-plan-decision.md)`,
   `blocks:` empty; no `blocked_by` on any ticket, since nothing waits):

   > Does a job that starts a container or builds an image **on one of the worker PCs** hold the shared server's heavy
   > slot (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`)? Choose one:
   > (a) No. The slot is the shared server's; a worker job of any kind runs beside the server's heavy job, bounded by the
   > worker's own limits and the pool's placing. (The plan's proposal; most throughput.)
   > (b) Yes, as today. Whoever submits such a job holds the server's slot for its whole run, wherever it runs. (What the
   > pool does until you answer.)
   > (c) A slot of its own for each worker: one heavy job per worker at a time, independent of the server's slot.

   The request states the cost (none in money; under (b) a container job on a worker, AP-65's item 2 for example, waits
   for the server's slot) and the cheapest alternative (b). No decision file is written by an agent; an answer of (a) or
   (c) becomes the maintainer's dated decision, and a later ticket changes the one check that condition 1 puts in.
2. **Architecture: a recorded skip, accepted; this record is it.** The third kind of machine was decided and bounded by
   the maintainer on 2026-12-18 (SSH from the server into one unprivileged user, nothing back). The pool belongs to the
   development space and gives a worker nothing of either space's credentials, so ADR-002's two spaces stand. An ADR
   would repeat that decision. `docs/architecture.md` gets the picture and the paragraph (condition 8).
3. **A full disk: report only, accepted.** The ticket asks for the report, and a job that fills 200 GB on one worker is
   likely to fill the next. A caller may resubmit with a larger `--disk`.
4. **The real-worker rows: for the pm, not a condition of this build.** Each of AP-64's seventeen items is proven
   against the stand-in, as the ticket requires ("Every item here is checked against a stand-in"), so the plan leaves no
   proof of an AP-64 item to another ticket and the `finish` rule on moving items word for word does not apply. The last
   row of the plan's table (cgroups killing without `EXIT`, podman's prune on real images, `ap-worker-off` mid-job) is
   the stand-in's stated limit. I pass it to the `pm` for AP-65 with one more point (condition 9).
5. **`run` loops in the caller's session, no timer: accepted.** A unit that ticks on its own is a deploy to the server
   and belongs to the first ticket that needs jobs to go on without a caller.

**Options weighed for question 1:** decide (a) myself (refused: RULES §4); block the ticket on the request (refused:
nothing in the mechanism needs the answer, and the pm's comment says the build goes on without it); keep the proposal in
code and only tell agents in prose (refused: a check that asserts the loosened behaviour is the loosening, and prose
does not stop an agent's `tick`); the pool asks for the slot for every `--heavy` job wherever it goes (chosen: it is
today's rule, and an answer of (a) changes one check).

## Rulings on compliance's notes

1. **Retention on the server: upheld, as condition 3.** The server's disk is nearly full (AP-57), so what the pool
   no longer needs goes; what may be the only copy of a result stays until its caller removes it, as the decision of
   2026-12-18 wants ("the server keeps the only copy of anything that matters").
2. **Redaction covers job output: upheld and widened, as condition 4.** Besides a job's `log.txt` and a worker's stderr,
   `ap-worker-info` carries `worker.name`, the name given at install, which may be the PC's own name. The guide's last
   section says "Worker names, addresses and the registry stay on the server", while item 15 prints registry file names.
   Both hold only if the registry file name is neutral and `ap-worker-info`'s own name is never shown.
3. **The heavy-slot proposal: upheld.** Ruling 1 and condition 1.

## Conditions (B = the builder shows it in the build record, R = the reviewer checks, T = the tester checks)

1. **(B, R, T) No heavy job without the slot, anywhere.** Until the request of ruling 1 is answered, a job submitted with
   `--heavy` is started on no worker and not on the server by a pool command that was not given `--heavy-slot held`. A
   command without it leaves the job waiting and prints `waiting for the heavy slot`; `run --heavy` without it ends at
   once with code 75 after that line, the job recorded as waiting, rather than looping. Item 14's row "a worker that
   answers in a later round takes it" is replaced by two rows: a `--heavy` job without the slot and a usable worker:
   nothing placed, no `rsync` or `systemd-run` in the stand-in's log (broken version: the slot check only on the server
   path); the same job with `--heavy-slot held`: placed on the worker (positive). `POOL.md` states the rule, links the
   decision and the request, and says that a light job holds no slot wherever it runs. The builder files the request in
   the build commit with the text of ruling 1. No file in `docs/decisions/` is written for it.
2. **(B, R) One row per case.** The `finish` skill allows no row for a group. These rows of the plan are split, one test
   and one seen-to-fail entry each: item 1 "not JSON; a JSON list", "a folder ...; a pipe ...; a link to nowhere",
   "`host` with a space, or with `@`", "`key` empty, or with a space"; item 3 "Truncated; empty; a list; not UTF-8;
   65 KiB"; item 7 "`EXIT` empty, or `x`"; item 13 "`.netrc`, `.git-credentials`", "a link (to anywhere), a pipe", "a
   job folder inside the server's private configuration folder or `~/.ssh`"; the read-file table's five feedings for
   each file. A broken version may be shared by cases only if `seen_to_fail.py` runs it against each case's own test and
   each fails; the build record lists every pair.
3. **(B, R, T) What the pool keeps on the server.** `jobs/<id>/inputs/` and `jobs/<id>/last/` are removed when the job
   reaches an end state (counted, failed, cancelled); a test shows it for each of the three, with a broken version that
   keeps them. `results/` and `orphans/` are kept until the caller removes them; `POOL.md` says so, why (they may be the
   only copy), and how much disk a result can take (no bound but the job's declared `--disk`).
4. **(B, R, T) Everything from a worker passes the one redaction function before it is printed or stored**: the tail of
   `log.txt`, the stderr of every remote command, `rsync`'s messages, the names of orphan folders, and any value of
   `ap-worker-info`. `ap-worker-info`'s `worker.name`, `user` and `workdir` are never printed or stored. One test per
   source, with the registry host and an address-shaped value planted in it (the no-disk log's last line; a remote
   stderr; a `worker.name` equal to the host), each with a broken version that skips the function for that source.
   `POOL.md` says that a registry file name is what every output shows, so it is to be neutral and never the PC's own
   name (the guide: "Worker names ... stay on the server").
5. **(B, R, T) The timeout overrides only lower.** `AGENT_PERCENT_POOL_TIMEOUTS` cannot set any value above its constant;
   `ConnectTimeout` and the answer time never exceed 10 s. A raising value is refused with one line and changes nothing.
   One test, with the broken version that takes the value as given.
6. **(B) The stand-in can be used by hand.** `POOL.md` says how a stand-in worker is made (registry file, the host-to-folder
   mapping, every settings word: answer, silent, disabled, garbage, full, slow, cut) so a checker can build its own
   workers without reading the tests.
7. **(B, R) `POOL.md` states the limits as they are:** the secret guard of item 13 is a list of what is bad, why (a job's
   inputs are arbitrary build files, so no list of good files exists), what it does not stop and what covers it, as the
   plan's text says; a push or pull is bounded by `rsync`'s idle time only, so a trickling transfer holds a round, and
   `cancel` meanwhile gets `pool busy`.
8. **(R) Documents.** `docs/architecture.md` names the decision of 2026-12-18 and says the pool is development-space only
   and ADR-002's two spaces stand. `infra/worker/README.md` is unchanged: `git diff --exit-code 8516277 --
   infra/worker/README.md` is empty on the built commit.
9. **(B) For the `pm`, named in the build record's open points:** whether AP-65 takes the real-worker checks of the plan's
   last table row, and that AP-65's record must not quote a worker's real name (condition 4). The build does not wait.
10. **(T) The tester's own cases, in a copy of its clone, each command alone.** Safety first: every pool command run by
    hand has the stand-in first on `PATH` and both `AGENT_PERCENT_WORKERS` and `AGENT_PERCENT_POOL_STATE` set to new
    scratch folders inside the copy, for example
    `PATH=<copy>/infra/worker/standin:/usr/bin:/bin AGENT_PERCENT_WORKERS=<copy>/t/workers AGENT_PERCENT_POOL_STATE=<copy>/t/state python3 -B <copy>/infra/worker/pool.py workers`;
    before the first, `PATH=<copy>/infra/worker/standin:/usr/bin:/bin command -v ssh` must print the stand-in's path.
    Never the default registry, never `HOME=` on a command line (the hook refuses it), never a host outside the
    documentation ranges. With workers made by its own hand (condition 6):
    1. `workers` with a reachable, a silent, a disabled and a full worker: each reason as item 4 says, no host in the output;
    2. `run` of a job that counts 20 steps with `cut` set: `EXIT` 0, 20 steps, the result counted;
    3. condition 1: `run --heavy` without `--heavy-slot held` beside a usable worker: code 75, the line, nothing in the
       stand-in's log but `ap-worker-info`;
    4. a job folder with a file `.env`, and one with a token-shaped value put together at run time: refused, nothing pushed;
    5. condition 5: a raising timeout refused;
    6. three silent workers at the real 10 s: `workers` ends within 12 s;
    7. by its own hand, the broken versions for: `BatchMode` dropped; asking one worker after another; the slot check
       of condition 1 only on the server path; the redaction skipped for the log of condition 4. Each makes a case fail.

    Running `infra/worker/test_pool.py` or `runs/AP-64/seen_to_fail.py` does not stand in for any step here. All of it
    is light, needs no network, worker, container, browser or user manager, and calls no outside service.
11. **(R) Placing the merge.** `git diff --name-only 8516277` on the built commit shows only paths under the deploy's
    `NOTHING`, so the merge deploys and restarts nothing; the finish record says so. Nobody installs a unit or timer,
    and nobody runs the pool against the real registry in this ticket: the first real use is AP-65.

## Every item has a check before the merge

| Item | Check (plan's section, as changed here) | Seen to fail on |
|---|---|---|
| 1 registry | item 1 rows, split by condition 2 | one broken version per case |
| 2 `BatchMode`, connect timeout | item 2 rows, condition 5 | `BatchMode` dropped; `ConnectTimeout=30`; raising override |
| 3 asking in parallel | item 3 rows, split | sequential asking; prefix parse; no `killpg` |
| 4 listing | item 4 rows; tester 10.1 | one broken version per reason |
| 5 placing | item 5 rows | `nproc` used; running jobs not counted; `>=` for `>` |
| 6 job and cut | item 6 rows; tester 10.2 | job inside the SSH session |
| 7 `EXIT` | item 7 rows, split | inactive counted finished; no cap; log not read |
| 8 results | item 8 rows | comparison removed; `rm` before pull; planted `git add` |
| 9 record, lost, slow | item 9 rows | memory-only record; never lost; lost by time since start |
| 10 cancel | item 10 rows | stop omitted; removal omitted |
| 11 worker disk | item 11 rows | no sweep; newest first; budget ignored; planted write |
| 12 one connection | item 12 rows | planted socket, `-L`, daemon URL, `-E` |
| 13 nothing secret | item 13 rows, split; tester 10.4 | one rule removed per case |
| 14 no worker | item 14 rows with condition 1; tester 10.3 | job failed; heavy run without the slot on either path |
| 15 no address | item 15 rows, condition 4 | raw stderr; unredacted source per condition 4 |
| 16 CI | `tools/check_ci_tests.py` | the step removed |
| 17 documents | `git diff --exit-code`; `POOL.md` against the constants; `grep` | a constant changed |

## Checked against the finish skill's first paragraph

- Plan cleared by compliance before the build; the ticket moves to `in-progress` by `tools/board.py` before the first
  build commit: the builder's to do.
- A guard says what it stops, what it does not, and what covers that: yes for item 13 in the plan; condition 7 puts it in
  `POOL.md`. Allow-lists where possible (the programs the pool starts, the paths it writes on a worker, no variables for a
  job, the registry's patterns, the whole-object shape); item 13's list of bad names has its reason.
- One row per case: not met in nine places; condition 2.
- Broken versions by a committed script, exact text asserted once, `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`: yes.
- Stops counted and kills by SIGKILL, not a caught error: yes (cut, restart, unit kill, worker off).
- Limits and what grows against them: listed; the transfer bound was misstated (condition 7), the timeout override could
  raise a limit (condition 5).
- Every file read, fed bad bytes, another shape, a folder, a pipe, a link to nowhere; the guard's policy (`check_private.py`)
  missing means deny: yes.
- A check for every item that the tester can run in its own clone: yes. No proof rests on the builder alone or on the
  live user manager (the stand-in `systemd-run` stands for it). No item moves to another ticket (ruling 4).
- Every command set here was given to `.claude/hooks/private_data.py` and `merge_email.py` as a Bash event (Evidence);
  none is refused. `show_checkout.py` acts on file edits only and `usage_guard.py` on usage, not on a command's text. The
  commands are within `tester.md`: in a copy of its clone, no outside service, no heavy work, no live service.

## Evidence

The two command hooks, fed each command of these conditions as a Bash event with the clone as `cwd` (paths shortened):

    0 private_data / 0 merge_email   python3 -B <clone>/infra/worker/test_pool.py
    0 / 0   PATH=<copy>/infra/worker/standin:/usr/bin:/bin AGENT_PERCENT_WORKERS=... AGENT_PERCENT_POOL_STATE=... python3 -B .../pool.py workers
    0 / 0   the same with `run <job> --cpus 1 --memory 1G --disk 1G --runtime 10m`, with and without `--heavy`, and `cancel <id>`
    0 / 0   PATH=<copy>/infra/worker/standin:/usr/bin:/bin command -v ssh rsync systemd-run
    0 / 0   git -C <clone> diff --exit-code 8516277 -- infra/worker/README.md
    0 / 0   python3 -B <clone>/tools/check_ci_tests.py
    0 / 0   PYTHONDONTWRITEBYTECODE=1 python3 -B <copy>/infra/worker/test_pool.py
    0 / 0   cp -a <clone> <copy>
    2 / 0   HOME=<scratch>/home python3 -B .../pool.py workers
            private_data: "no command names a variable that gives git other settings (GIT_CONFIG, GIT_DIR, HOME and the like)"

The last line is why condition 10 forbids `HOME=` on a command line; the plan's tests set `HOME` inside Python, which no
hook sees and which is allowed. Nothing was built, started or run against a worker; no suite was run.

## What would make me revisit

- The maintainer answers the heavy-slot request: (a) or (c) needs a later ticket to change condition 1's check.
- The round of three silent workers passes 12 s in CI or on the server: the margin was measured at load 2 here only.
- AP-65 finds the real `ap-worker-info`, `systemd-run --user` or `rsync` behaving otherwise than the stand-in on a point an
  item rests on (for example `EXIT` written after a cgroup kill, or the unit surviving a drop differently).
- A worker's address or real name is seen in any output, record or commit.
- A trickling transfer is seen to hold the pool for more than a round in real use, or a fourth worker is registered.

## Workflow observations

- The plan read the decision's revisit line as an answer. A revisit trigger in a maintainer's decision names when the
  maintainer looks again; a plan that leans on it is proposing a loosening, and saying so up front would save a round.
- The guide's "Worker names ... stay on the server" and item 15's "named by their registry file name only" pull in
  different directions; neither the pm nor compliance named it. A ticket that quotes a contract could be checked line by
  line against it at the board stage.
