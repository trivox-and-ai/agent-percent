# `infra/monitor/` — the resource monitor (AP-40)

What it does and why: `docs/monitoring.md`. Levels: `thresholds.toml`. Tests: `python3 infra/monitor/test_monitor.py`
(fake probes, nothing real is touched). Mutations: `python3 infra/monitor/seen_to_fail.py`, several minutes, longer than
a tool call's 120 s foreground limit: run it in the background. On the show's server `deploy install` (AP-24, `infra/prod-server/README.md`) installs it with the deploy's own units;
the steps below are the same by hand, until AP-23's setup script takes them over.

## Install, as the project's user (no administrator rights)

`checkout` is the show's own checkout of `main` (AP-41), not a development checkout.

```sh
checkout=...                                  # the show's own checkout of main
mkdir -p ~/.config/systemd/user
sed "s|@CHECKOUT@|$checkout|" "$checkout/infra/monitor/agent-percent-monitor.service" \
    > ~/.config/systemd/user/agent-percent-monitor.service
cp "$checkout/infra/monitor/agent-percent-monitor.timer" ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now agent-percent-monitor.timer
systemctl --user list-timers agent-percent-monitor.timer      # the next run is within a minute
loginctl show-user "$(id -un)" --property=Linger              # Linger=yes: the timer survives a restart
```

## Push on

The maintainer, or an admin session on the maintainer's word, writes the ntfy topic as one line; it is never committed
or printed. Without the file push is off.

```sh
mkdir -p ~/.config/agent-percent-monitor
(umask 077; cat > ~/.config/agent-percent-monitor/ntfy-topic)     # type the topic, then Ctrl-D
```

## Requests for a person

`python3 infra/monitor/monitor.py brief` names the request texts waiting in the outbox. In a development checkout on a
branch: `python3 infra/monitor/monitor.py file-requests .`, then commit the new files in `admin/requests/` and open a
pull request.

## What it costs

Each reading records `cost.cpu_s` (the round and the commands it waited for) and `cost.daemon_s` (the container
daemon while asked). After an hour, the share of one core:

```sh
tail -n 60 ~/.local/state/agent-percent-monitor/readings.jsonl | python3 -c \
  'import json,sys; r=[json.loads(l)["cost"] for l in sys.stdin]; print(round(sum(c["cpu_s"]+c["daemon_s"] for c in r)/36, 3), "% of one core")'
```

## Uninstall

```sh
systemctl --user disable --now agent-percent-monitor.timer
rm ~/.config/systemd/user/agent-percent-monitor.service ~/.config/systemd/user/agent-percent-monitor.timer
systemctl --user daemon-reload
```
