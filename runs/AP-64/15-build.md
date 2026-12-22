---
ticket: AP-64
stage: build
role: developer
result: done
commit: b6316d2dcbca82850fa1ffc95127fe2e9ecdb27b
model: opus
tokens_out: total 353811
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Built the plan with all eleven conditions: `infra/worker/pool.py` (the pool), `test_pool.py` (178 tests, a CI job of
its own), the stand-in worker in `infra/worker/standin/`, `POOL.md`, and `runs/AP-64/seen_to_fail.py`: 179 broken
versions, each caught by its own test. The heavy-slot request is filed; no ticket is blocked; the guide is unchanged.

## What was done

Read: `.claude/rules/RULES.md`, `CLAUDE.md`, the ticket with its three comments, `infra/worker/README.md` (the guide),
`install-worker.sh` (the `worker.json` and `ap-worker-info` part), `runs/AP-64/12-plan.md`, `13-compliance-plan.md`,
`14-plan-decision.md`, `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, `tools/check_ci_tests.py`'s
rules, `tools/check_private.py`'s patterns, `.github/workflows/ci.yml`, `runs/AP-69/seen_to_fail.py` (the model), the
templates. No real worker was reached; no registry file, `~/.ssh` key, credential or environment file was read; no
container, browser or show was started; at most two test processes ran at a time.

Commits: `c3000d85dbef7b5d124ab212f57839f2fe56686e` (the build) and `b6316d2dcbca82850fa1ffc95127fe2e9ecdb27b` (one
assertion added to the cut test, below). The ticket was moved to in progress before them (`9198aa4`).

| File | What |
|---|---|
| `infra/worker/pool.py` | new: `workers`, `submit`, `tick`, `run`, `status`, `cancel`, as the plan's table; standard library; 1314 lines (the plan estimated 750) |
| `infra/worker/test_pool.py` | new: 178 tests in 20 classes, one per item or condition, plus `Files` (the read-file table) |
| `infra/worker/standin/` | new: `ssh`, `systemd-run`, `systemctl`, `ap-worker-info`, `podman`, `nproc`, the unit supervisor `_unit.py`, the shared `_world.py`, and `audit_run.py` (runs the pool under a Python audit hook for item 8 and 12) |
| `infra/worker/POOL.md` | new: the pool's notes (item 17; conditions 1, 3, 4, 5, 6, 7) |
| `runs/AP-64/seen_to_fail.py` | new: 179 broken versions, one row per case |
| `.github/workflows/ci.yml` | a job `worker-pool`: checkout, then `python3 -B infra/worker/test_pool.py`, `timeout-minutes: 10` |
| `infra/README.md`, `docs/architecture.md`, `STATUS.md` | name `infra/worker/` and the pool; architecture gets the worker in its picture and the paragraph of condition 8; STATUS an open item for the request and a key fact |
| `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md` | new: condition 1's request, the decider's text, `kind: rule-loosening`, `blocks:` empty |

### The conditions

1. **No heavy job without the slot.** A `--heavy` job is placed on no worker and not on the server unless the command
   has `--heavy-slot held`; `run --heavy` without it prints `waiting for the heavy slot` and ends with 75, the job
   recorded as waiting. Stricter than the plan: only one heavy job runs at a time, wherever (option (b) of the request).
   Tests `NoWorker.test_a_heavy_job_without_the_slot_is_placed_nowhere` (no rsync, no `systemd-run` in the stand-in's
   log; broken: the slot check only on the server path), `..._with_the_slot_is_placed_on_the_worker` (positive),
   `test_run_heavy_without_the_slot_ends_at_once_with_75`, `..._does_not_run_on_the_server`,
   `..._with_the_slot_runs_on_the_server_when_no_worker_answers`. The request is filed in the build commit; no file
   in `docs/decisions/` was written. `POOL.md`, "The heavy slot", states the rule and links both.
2. **One row per case.** Every grouped row is split, each with its own test and its own seen-to-fail row; a shared
   broken version is run against each case's own test (the list below shows every pair).
3. **What the pool keeps.** `inputs/`, `last/` and the server work folder go when a job is counted, failed or cancelled
   (`Keeping`, three tests, one broken version each run); `results/` and `orphans/` stay, said in `POOL.md`.
4. **Everything from a worker passes the one redaction.** Tests for the log's last line naming the host, a remote stderr
   naming two addresses, rsync's message with `user@host`, an orphan folder named like an address, and
   `ap-worker-info`'s own `name` (never printed or stored, and redacted where a job's log carries it), each with a
   broken version that bypasses the redaction for that source. `POOL.md`, "Names, never addresses", says to name a
   registry file neutrally.
5. **Overrides only lower.** `Limits.test_a_raising_timeout_override_is_refused_and_changes_nothing`; whole seconds of at
   least 1 for `connect` and `rsync`.
6. **The stand-in by hand.** `POOL.md`, "The stand-in": how to make a worker, the host-to-folder mapping, every setting.
7. **Limits as they are.** `POOL.md`, "Nothing secret, and its limits" and "Other limits, as they are".
8. **Documents.** `git diff --exit-code 8516277 -- infra/worker/README.md` is empty (Evidence).
9. **For the pm:** under open points.
10. **The tester's own cases:** left to the tester.
11. **Placing the merge:** every changed path is under the deploy's `NOTHING` (Evidence).

### Where the build differs from the plan, and why

- **The stand-in's `cut`.** With the job detached, no connection is open while it runs, so a cut "0.5 s after it opens"
  would never fire and the test's "at least one cut fired" could not hold. The connection that starts a job (its command
  names `run.sh`) is held open until the cut time and always cut, as a connection that drops before its close is seen;
  any other connection still open at that time is cut too. The cut is 1.5 s, the job 20 steps of 0.2 s.
- **The cut test also requires one attempt.** In the full run on `c3000d8` the broken version (the job run inside the SSH
  session) passed once: the counter job resumes from the state fetched after each kill, and three cut attempts reached
  20 steps. `b6316d2` adds "attempts is 1"; that broken version then fails with "3 != 1".
- **`run_bounded` reads with a selector** instead of waiting for end of file, so a child that holds the pipe cannot keep
  a call open; `killpg` still matters, and the test shows the child left alive without it.
- **"Answers kept from the round before"** has no natural broken version (the pool keeps no answer between rounds); the
  row's broken version is planted (a file in the state that makes the next round reuse an answer).
- **The lock's content is never read**, so its bytes and shape rows have a planted broken version (the content read as a
  number). The checksum list and `ap-worker-info`'s output are streams: bad bytes and another shape apply, a folder, a
  pipe and a link do not (a link or a pipe in a job folder is skipped by `find -type f` and by rsync's `--no-links
  --no-specials`, so they are neither listed nor fetched). `install-worker.sh` is read by a test only; when it cannot be
  read that test fails, which is the direction wanted, so it is not fed.
- **The bracketed IPv6 row** names a second documentation address in the host-key message; the broken version is the
  IPv6 pattern removed from the redaction (the registry host itself is replaced as exact text in either form).
- **Small additions:** a killed job's folder is fetched as its last state before it runs again, and pushes exclude
  `/EXIT`; a failed job prints its log's last line, redacted; a job on the server is bounded by its runtime without the
  grace; `workers` takes no lock and writes nothing.

### What would make the decider revisit

None came true. The round of three silent workers at the real 10 s ended within 12 s in every run of
`Asking.test_three_silent_workers_at_the_real_answer_time_end_within_one` (the full suite twice and both seen-to-fail
runs, at a load average near 2 with another agent's work beside it); nothing ran on a real worker; no worker address or
real name was seen in any output, record or commit; no transfer was seen to trickle and no fourth worker was registered.

## Evidence

- `git rev-parse HEAD` on the record's commit gives `b6316d2dcbca82850fa1ffc95127fe2e9ecdb27b`.
- `python3 -B infra/worker/test_pool.py <classes>` on `b6316d2`, in two parts side by side: `Ran 81 tests in 208.304s,
  OK` and `Ran 97 tests in 358.452s, OK`; 178 tests in all (`loadTestsFromModule` counts 178).
- `python3 -B runs/AP-64/seen_to_fail.py 1/2` and `2/2` on `c3000d8`: `unchanged copy: 90 tests, OK` and `86 tests, OK`;
  `90 broken versions, 1 not caught` and `89 broken versions, 0 not caught`. The one not caught is the cut row above; on
  `b6316d2`: `caught | 6 the job run inside the SSH session | test_a_cut_connection_does_not_end_the_job |
  AssertionError: 3 != 1 : the job was started again: the cut ended it`, `1 broken versions, 0 not caught`.
- An earlier full run, before `c3000d8`, missed three rows, each a weak test, all fixed before the commit and caught in
  the run on it: a dash-led host value that also held `=` (refused for another reason); the Listing tests erred instead
  of failing when the pool crashed (setUp now asserts, and the clean-up is registered with `addCleanup`); and the test's
  own clean-up read a `server.json` that the test had made a pipe, so the test hung (it now reads it as the pool does).
- `python3 tools/check_ci_tests.py`: `every test file is run or listed: 15 run, 1 listed`.
- `python3 tools/check_private.py staged` before each commit: nothing refused (it warned that the private list is
  missing here).
- `git diff --exit-code 8516277 -- infra/worker/README.md`: empty, exit 0. `Documents.test_the_guide_is_unchanged`
  compares its SHA-256 with the guide of `8516277`.
- `git diff --name-only 8516277` on `b6316d2`: `.github/workflows/ci.yml`, `STATUS.md`, `admin/requests/...`,
  `board/in-progress/001-AP-64.md`, `docs/architecture.md`, `infra/README.md`, `infra/worker/...`, `runs/AP-64/...`:
  every path is under the deploy's `NOTHING`, so the merge deploys and restarts nothing.
- A smoke run by hand before the tests (stand-in first on `PATH`, `command -v ssh` printing the stand-in's path, scratch
  registry and state): `workers` showed the worker usable; `run` of a one-line job ended with 0 after 4.4 s and the
  result counted. It showed one bug, fixed before the commit: the sweep tried to fetch the folder of a job counted in the
  same round.

### Every broken version and the test it fails

| Broken version (file, when not `pool.py`) | Its test | Seen |
|---|---|---|
| 1 only the first registry file read | `Registry.test_two_valid_files_are_both_usable` | caught |
| 1 a fixed name for *.json | `Registry.test_a_second_file_and_nothing_else_makes_a_second_worker_usable` | caught |
| 1 AGENT_PERCENT_WORKERS ignored | `Registry.test_the_override_folder_is_read` | caught |
| 1 another default path | `Registry.test_without_the_override_the_guides_folder_under_home_is_read` | caught |
| 1 the field check removed for host | `Registry.test_host_missing_is_skipped` | caught |
| 1 the field check removed for user | `Registry.test_user_missing_is_skipped` | caught |
| 1 the field check removed for key | `Registry.test_key_missing_is_skipped` | caught |
| 1 the type check removed | `Registry.test_host_a_number_is_skipped` | caught |
| 1 the pattern on host lets a dash lead | `Registry.test_host_beginning_with_a_dash_is_skipped` | caught |
| 1 the pattern on host widened to any text (space) | `Registry.test_host_with_a_space_is_skipped` | caught |
| 1 the pattern on host widened to any text (@) | `Registry.test_host_with_an_at_sign_is_skipped` | caught |
| 1 the pattern on user removed | `Registry.test_user_not_a_user_name_is_skipped` | caught |
| 1 the key check removed (empty) | `Registry.test_key_empty_is_skipped` | caught |
| 1 the key check removed (a space) | `Registry.test_key_with_a_space_is_skipped` | caught |
| 1 the decode error not caught | `Registry.test_not_utf8_is_skipped` | caught |
| 1 not JSON not caught | `Registry.test_not_json_is_skipped` | caught |
| 1 the shape check removed | `Registry.test_a_json_list_is_skipped` | caught |
| 1 opened without the regular-file check (folder) | `Registry.test_a_folder_named_json_is_skipped` | caught |
| 1 opened without the regular-file check (pipe) | `Registry.test_a_pipe_named_json_is_skipped_at_once` | caught |
| 1 opened without the regular-file check (link) | `Registry.test_a_link_to_nowhere_is_skipped` | caught |
| 1 the size cap removed | `Registry.test_a_file_larger_than_64_kib_is_skipped` | caught |
| 1 the name check removed | `Registry.test_a_file_name_not_lowercase_is_skipped` | caught |
| 1 the reserved name let through | `Registry.test_the_reserved_name_server_is_skipped` | caught |
| 1 the line prints the value read | `Registry.test_a_skip_is_one_line_naming_the_file_and_none_of_its_content` | caught |
| 1 the cap of 32 removed | `Registry.test_forty_files_32_are_read_and_8_skipped_with_a_line` | caught |
| 2 BatchMode dropped from the one argv builder | `Batch.test_every_ssh_call_has_the_key_batchmode_the_user_and_a_connect_timeout` | caught |
| 2 rsync -e built without BatchMode | `Batch.test_every_rsync_call_has_them_too` | caught |
| 2 BatchMode dropped (a refused key) | `Batch.test_a_refused_key_ends_at_once` | caught |
| 2 stdin inherited | `Batch.test_stdin_of_every_call_is_closed` | caught |
| 2 ConnectTimeout=30 | `Batch.test_the_connect_timeout_is_at_most_10_seconds` | caught |
| 3 only the first line read | `Asking.test_an_answer_over_many_lines_in_two_writes_is_read_whole` | caught |
| 3 raw_decode takes the first object | `Asking.test_two_json_objects_one_after_the_other_are_not_one` | caught |
| 3 raw_decode takes the object before a word | `Asking.test_one_object_and_a_trailing_word_is_not_one` | caught |
| 3 a prefix parse (truncated) | `Asking.test_a_truncated_answer_is_not_one` | caught |
| 3 a prefix parse (empty) | `Asking.test_an_empty_answer_is_not_one` | caught |
| 3 the shape check removed (a list) | `Asking.test_a_list_is_not_one` | caught |
| 3 the decode error not caught | `Asking.test_an_answer_not_utf8_is_not_one` | caught |
| 3 the cap removed | `Asking.test_an_answer_of_65_kib_is_not_one` | caught |
| 3 enabled not read | `Asking.test_enabled_false_gets_no_job` | caught |
| 3 the boolean type check removed | `Asking.test_enabled_the_string_false_is_not_one` | caught |
| 3 no timeout on the call | `Asking.test_one_silent_worker_ends_within_the_answer_time` | caught |
| 3 kill of the process instead of killpg | `Asking.test_a_silent_worker_whose_child_holds_the_pipe_leaves_no_process` | caught |
| 3 asking one worker after another | `Asking.test_three_silent_workers_at_the_real_answer_time_end_within_one` | caught |
| 3 answers kept from the round before | `Asking.test_every_round_asks_anew_and_uses_no_older_answer` | caught |
| 4 silent reported as not one JSON object | `Listing.test_silent_is_no_answer` | caught |
| 4 the shape check removed | `Listing.test_garbage_is_not_one_json_object` | caught |
| 4 enabled not read | `Listing.test_disabled_is_enabled_false` | caught |
| 4 the disk check removed | `Listing.test_full_is_too_little_free_disk` | caught |
| 4 running jobs not counted | `Listing.test_busy_is_too_few_free_cores` | caught |
| 4 the memory check removed | `Listing.test_busy_memory_is_too_little_memory` | caught |
| 4 the desk not printed | `Listing.test_at_the_desk_is_yes_for_the_one_and_no_for_the_others` | caught |
| 5 the limit taken from a call of nproc | `Placing.test_four_cores_beside_four_running_are_not_placed` | caught |
| 5 memory of running jobs not added | `Placing.test_eight_gigabytes_beside_twelve_under_sixteen_are_not_placed` | caught |
| 5 the need not subtracted | `Placing.test_free_15_gib_need_6_with_a_margin_of_10_is_not_placed` | caught |
| 5 >= for > | `Placing.test_free_minus_need_exactly_the_margin_is_not_placed` | caught |
| 5 the first usable taken (cores) | `Placing.test_the_worker_with_more_free_cores_is_chosen` | caught |
| 5 the first usable taken (disk) | `Placing.test_with_equal_cores_the_worker_with_more_free_disk_is_chosen` | caught |
| 5 a job above every worker waits for ever | `Placing.test_a_job_above_every_workers_limits_runs_on_the_server` | caught |
| 5 the job's limits not checked against the worker's | `Placing.test_the_start_command_carries_the_jobs_own_limits_and_refuses_above_the_workers` | caught |
| 6 the run.sh check removed | `Job.test_a_folder_without_run_sh_is_refused` | caught |
| 6 another target folder | `Job.test_the_push_goes_to_jobs_id_with_rsync_a_and_the_ssh` | caught |
| 6 --collect dropped | `Job.test_the_start_command_is_the_guides_element_by_element` | caught |
| 6 a relative working directory | `Job.test_the_start_command_is_the_guides_element_by_element` | caught |
| 6 RuntimeMaxSec dropped | `Job.test_the_start_command_is_the_guides_element_by_element` | caught |
| 6 the job run inside the SSH session | `Job.test_a_cut_connection_does_not_end_the_job` | caught |
| 7 a finished unit taken as done without EXIT | `Exit.test_a_unit_gone_without_exit_is_not_finished` | caught |
| 7 an inactive unit counted finished | `Exit.test_a_unit_killed_without_exit_runs_again_and_then_counts` | caught |
| 7 no cap on attempts | `Exit.test_killed_three_times_fails_with_no_fourth_start` | caught |
| 7 the content of EXIT not checked (empty) | `Exit.test_an_empty_exit_counts_as_killed` | caught |
| 7 the content of EXIT not checked (x) | `Exit.test_an_exit_of_x_counts_as_killed` | caught |
| 7 EXIT not read | `Exit.test_exit_3_is_reported_failed_with_exit_3` | caught |
| 7 the log not read | `Exit.test_no_space_at_the_end_of_the_log_is_failed_for_want_of_disk_on_that_worker` | caught |
| 7 the whole log searched | `Exit.test_the_words_in_the_middle_of_a_long_log_are_a_plain_failure` | caught |
| 8 the comparison removed | `Results.test_a_byte_changed_after_the_list_is_pulled_again_then_fetch_failed` | caught |
| 8 only files present compared | `Results.test_a_listed_file_missing_on_the_server_is_not_counted` | caught |
| 8 the git check-ignore refusal removed | `Results.test_a_state_folder_inside_a_git_work_tree_that_does_not_ignore_it_is_refused` | caught |
| 8 rm before the pull | `Results.test_the_worker_folder_is_removed_only_after_counting` | caught |
| 8 a planted git add results/ | `Results.test_the_pool_starts_no_git_but_check_ignore_and_no_gh` | caught |
| 9 the record kept in memory only | `Record.test_a_restart_finds_the_job_by_its_record` | caught |
| 9 no .prev | `Record.test_a_truncated_record_falls_back_to_the_one_before` | caught |
| 9 resumed from the original inputs | `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state` | caught |
| 9 a worker never declared lost | `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state` | caught |
| 9 lost at the first silent round | `Record.test_silent_for_less_than_the_timeout_stays_with_its_worker` | caught |
| 9 the round count removed | `Record.test_a_clock_step_does_not_declare_a_worker_lost` | caught |
| 9 the future time kept | `Record.test_a_last_seen_in_the_future_is_taken_as_now` | caught |
| 9 lost by time since start | `Record.test_a_slow_job_on_an_answering_worker_is_not_lost` | caught |
| 9 no bound on a unit reported active | `Record.test_a_unit_still_active_past_its_runtime_and_grace_counts_killed` | caught |
| 9 a disabled worker still polled | `Record.test_enabled_false_mid_job_sends_only_ap_worker_info_and_the_job_runs_on_b` | caught |
| 9 a systemctl stop sent to a disabled worker | `Record.test_enabled_false_mid_job_sends_no_stop` | caught |
| 10 the stop omitted | `Cancel.test_cancel_stops_the_unit_then_removes_the_folder` | caught |
| 10 the removal omitted | `Cancel.test_cancel_stops_the_unit_then_removes_the_folder` | caught |
| 10 a cancelled job forgotten, its folder left | `Cancel.test_cancel_while_the_worker_is_silent_is_done_at_its_next_answer` | caught |
| c3 inputs and last kept (counted) | `Keeping.test_inputs_and_last_go_when_a_job_is_counted` | caught |
| c3 inputs and last kept (failed) | `Keeping.test_inputs_and_last_go_when_a_job_failed` | caught |
| c3 inputs and last kept (cancelled) | `Keeping.test_inputs_and_last_go_when_a_job_is_cancelled` | caught |
| 11 the removal after counting skipped | `Tidy.test_the_job_folder_is_gone_after_counting` | caught |
| 11 no orphan sweep | `Tidy.test_an_unknown_folder_in_jobs_is_fetched_into_orphans_and_removed` | caught |
| 11 newest first | `Tidy.test_over_budget_the_least_recently_used_entries_go_first` | caught |
| 11 the budget ignored | `Tidy.test_over_budget_the_least_recently_used_entries_go_first` | caught |
| 11 podman's prune not called | `Tidy.test_podman_prune_comes_before_entries_are_removed` | caught |
| 11 a planted touch .ap-pool-seen | `Tidy.test_nothing_is_written_outside_jobs_and_cache` | caught |
| 12 a planted reachability probe | `OneConnection.test_no_socket_and_only_ssh_rsync_sh_and_git_check_ignore` | caught |
| 12 a planted -L | `OneConnection.test_no_forwarding_and_clear_all_forwardings_in_every_ssh_argv` | caught |
| 12 a planted daemon URL | `OneConnection.test_rsync_only_through_ssh` | caught |
| 12 a planted -E AP_SERVER=<the server's name> | `OneConnection.test_no_variables_and_no_server_name_in_remote_commands` | caught |
| 13 the env-file name rule removed | `Secrets.test_a_file_named_env_is_refused` | caught |
| 13 the env-file suffix rule removed | `Secrets.test_a_file_ending_in_env_is_refused` | caught |
| 13 the credentials folder rule removed | `Secrets.test_a_path_through_a_credentials_folder_is_refused` | caught |
| 13 the key-name rule removed | `Secrets.test_a_file_named_like_a_private_key_is_refused` | caught |
| 13 the content scan for a private key removed | `Secrets.test_a_private_key_block_is_refused` | caught |
| 13 the token patterns removed (GitHub) | `Secrets.test_a_github_token_is_refused` | caught |
| 13 the token patterns removed (model key) | `Secrets.test_a_model_api_key_is_refused` | caught |
| 13 .netrc cut from the name list | `Secrets.test_a_netrc_is_refused` | caught |
| 13 .git-credentials cut from the name list | `Secrets.test_a_git_credentials_file_is_refused` | caught |
| 13 links followed | `Secrets.test_a_link_is_refused` | caught |
| 13 pipes let through | `Secrets.test_a_pipe_is_refused` | caught |
| 13 the private-configuration rule removed | `Secrets.test_a_folder_inside_the_servers_private_configuration_is_refused` | caught |
| 13 the ~/.ssh rule removed | `Secrets.test_a_folder_inside_ssh_is_refused` | caught |
| 13 an --env option accepted | `Secrets.test_a_variable_for_the_job_is_refused` | caught |
| 13 a planted SendEnv=GITHUB_TOKEN | `Secrets.test_a_token_in_the_pools_own_environment_never_reaches_the_worker` | caught |
| 14 the job failed when no worker answers (empty registry) | `NoWorker.test_an_empty_registry_runs_a_light_job_on_the_server` | caught |
| 14 the job failed when no worker answers (all silent) | `NoWorker.test_all_workers_silent_runs_it_on_the_server_too` | caught |
| c1 the slot check only on the server path | `NoWorker.test_a_heavy_job_without_the_slot_is_placed_nowhere` | caught |
| c1 run --heavy loops instead of ending with 75 | `NoWorker.test_run_heavy_without_the_slot_ends_at_once_with_75` | caught |
| c1 a heavy job run on the server without the slot | `NoWorker.test_a_heavy_job_without_the_slot_does_not_run_on_the_server` | caught |
| 14 the pid alone (a reused pid) | `NoWorker.test_a_restart_finds_a_server_job_by_its_pid_and_start_time` | caught |
| 15 the raw stderr printed | `NoAddress.test_a_connect_timeout_message_shows_the_name_only` | caught |
| 15 rsync's message printed raw | `NoAddress.test_rsyncs_message_naming_user_and_host_shows_the_name_only` | caught |
| 15 the redaction without the IPv6 pattern | `NoAddress.test_a_host_key_message_naming_an_address_in_brackets_is_redacted` | caught |
| 15 the traceback printed | `NoAddress.test_an_unexpected_error_is_one_fixed_line` | caught |
| 15 the host stored | `NoAddress.test_the_record_and_events_hold_names_only` | caught |
| c4 the log's last line not redacted | `NoAddress.test_the_last_line_of_a_log_naming_the_host_is_redacted` | caught |
| c4 a remote stderr not redacted | `NoAddress.test_a_remote_stderr_naming_an_address_is_redacted` | caught |
| c4 ap-worker-info's own name not redacted | `NoAddress.test_the_workers_own_name_is_never_shown` | caught |
| c4 an orphan's name not redacted | `NoAddress.test_an_orphan_folder_named_like_an_address_is_redacted` | caught |
| limit the flock removed | `Limits.test_a_second_pool_command_gets_pool_busy` | caught |
| c5 a raising override taken | `Limits.test_a_raising_timeout_override_is_refused_and_changes_nothing` | caught |
| 17 a value of POOL.md changed (`infra/worker/POOL.md`) | `Documents.test_pool_md_holds_the_constants_of_pool_py` | caught |
| 17 the guide changed (`infra/worker/README.md`) | `Documents.test_the_guide_is_unchanged` | caught |
| 17 infra/README.md without the pool (`infra/README.md`) | `Documents.test_infra_readme_architecture_and_status_name_the_pool` | caught |
| 17 docs/architecture.md without the pool (`docs/architecture.md`) | `Documents.test_infra_readme_architecture_and_status_name_the_pool` | caught |
| 17 STATUS.md without the pool (`STATUS.md`) | `Documents.test_infra_readme_architecture_and_status_name_the_pool` | caught |
| 3 limits.cpus read from another place | `Documents.test_the_shape_of_install_worker_sh_is_what_the_pool_reads` | caught |
| 16 the CI step removed (`.github/workflows/ci.yml`) | `CI` | caught |
| file record, bytes: the decode error not caught | `Files.test_record_bytes` | caught |
| file record, shape: the shape not checked | `Files.test_record_shape` | caught |
| file record, folder: a plain open | `Files.test_record_folder` | caught |
| file record, pipe: a plain open | `Files.test_record_pipe` | caught |
| file record, link: a plain open | `Files.test_record_link` | caught |
| file events, bytes: the decode error not caught | `Files.test_events_bytes` | caught |
| file events, shape: the shape not checked | `Files.test_events_shape` | caught |
| file events, folder: a plain open | `Files.test_events_folder` | caught |
| file events, pipe: a plain open | `Files.test_events_pipe` | caught |
| file events, link: a plain open | `Files.test_events_link` | caught |
| file lock, bytes: the lock's content read as a number | `Files.test_lock_bytes` | caught |
| file lock, shape: the lock's content read as a number | `Files.test_lock_shape` | caught |
| file lock, folder: a plain open | `Files.test_lock_folder` | caught |
| file lock, pipe: a plain open | `Files.test_lock_pipe` | caught |
| file lock, link: a plain open | `Files.test_lock_link` | caught |
| file pid, bytes: the decode error not caught | `Files.test_pid_bytes` | caught |
| file pid, shape: the shape not checked | `Files.test_pid_shape` | caught |
| file pid, folder: a plain open | `Files.test_pid_folder` | caught |
| file pid, pipe: a plain open | `Files.test_pid_pipe` | caught |
| file pid, link: a plain open | `Files.test_pid_link` | caught |
| file exit, bytes: the decode error not caught | `Files.test_exit_bytes` | caught |
| file exit, shape: the shape not checked | `Files.test_exit_shape` | caught |
| file exit, folder: a plain open | `Files.test_exit_folder` | caught |
| file exit, pipe: a plain open | `Files.test_exit_pipe` | caught |
| file exit, link: a plain open | `Files.test_exit_link` | caught |
| file log, bytes: the tail decoded strictly | `Files.test_log_bytes` | caught |
| file log, shape: the first 4 KiB read instead of the last | `Files.test_log_shape` | caught |
| file log, folder: a plain open | `Files.test_log_folder` | caught |
| file log, pipe: a plain open | `Files.test_log_pipe` | caught |
| file log, link: a plain open | `Files.test_log_link` | caught |
| file guard, bytes: a plain read_text | `Files.test_guard_bytes` | caught |
| file guard, shape: the shape not checked | `Files.test_guard_shape` | caught |
| file guard, folder: a plain open | `Files.test_guard_folder` | caught |
| file guard, pipe: a plain open | `Files.test_guard_pipe` | caught |
| file guard, link: a plain open | `Files.test_guard_link` | caught |

The CI row ran `tools/check_ci_tests.py` in a copy made a Git repository of the tracked files; it failed naming
`infra/worker/test_pool.py`.

## Decisions and open points

- **Filed:** `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md` (condition 1); no `blocked_by` set.
- **For the `pm` (condition 9):** whether AP-65 takes the real-worker checks of the plan's last table row (`MemoryMax`
  and `RuntimeMaxSec` killing without `EXIT` under real cgroups, podman's pruning on real images, `ap-worker-off`
  mid-job), and that AP-65's record must not quote a worker's real name: its registry file is named neutrally
  (`POOL.md`). Also for AP-65: `podman system df --format json`'s `RawSize` field, which the pool reads for the image
  total, is the stand-in's; on a real worker a missing field counts as no images.
- **Left to the reviewer:** conditions 2, 3, 4, 7, 8 and 11; the differences from the plan above.
- **Left to the tester:** condition 10, its own cases by its own hand, in a copy of its clone; `POOL.md`, "The stand-in",
  says how to make workers. All of it is light.
- The stand-ins write `infra/worker/standin/__pycache__/` when run (ignored by Git); harmless, noted.
- A full run of `seen_to_fail.py` takes about 35 minutes in two parts on this server; the suite about 6.

## Workflow observations

- The seen-to-fail script found four weak tests that passed the code and would have passed a broken version too; each
  looked right when written. Running it before the commit, not after, is what made that cheap.
- A resumable test job hides a broken version that kills it: a test of "the job survives" should also count attempts.
- The decider's "every connection is cut 0.5 s after it opens" cannot fire once the design is right, because no
  connection stays open; a stand-in setting has to be read against the correct design as well as the broken one.

## After the build (coordinator, finish step 1)

After `main` was merged in (7596090), the coordinator ran every tracked `test_*.py` whose text names a changed file's
base name, one at a time at low priority, while two other builds ran on the machine. Ten files passed. The first run of
`infra/worker/test_pool.py` failed 3 of 178 tests in 869 s. Only its summary line was kept, so which three is not
known. A second run alone, on the same commit, passed all 178 in 445 s. `test_deploy_live.py` was not run, because it
starts a test show and the heavy slot was held by another build. Three failures that do not repeat under less load
suggest tests that depend on timing. That is open for the review, the test and the retro.
