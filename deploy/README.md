# deploy/ (pyinfra prototype)

These are fleet-wide versions of the per-host `just` recipes, run from one machine over SSH with [pyinfra](https://pyinfra.com). The `just` recipes still work for one-off work on a single host.

| File | Does |
|---|---|
| `inventory.py` | hosts and per-host settings (checkout path, ssh user, sudo); pailiah is left out |
| `upgrade.py` | **Linux:** `apt update`, then the apt-listbugs gate (Debian), `apt upgrade`, a pending-reboot report, and the container check. **macOS:** `brew update`/`upgrade`, then restart node_exporter |
| `valinor.py` | **Linux:** `git pull --ff-only`, `compose pull` (retried), `compose up -d`, an Alloy reload if `alloy/` changed, and the container check. **macOS:** `git pull`, and reinstall the LaunchDaemon if `mayalaran/` changed |
| `tasks/` | shared helpers and shell snippets |

## Running
From this directory, on any machine that can SSH to the hosts (pyinfra version pinned in `requirements.txt`, which Renovate tracks):
```sh
uv run --with-requirements requirements.txt pyinfra inventory.py upgrade.py           # shows the plan, asks before running
uv run --with-requirements requirements.txt pyinfra inventory.py valinor.py --limit timbre
uv run --with-requirements requirements.txt pyinfra inventory.py valinor.py -y -vvv   # no prompt, show every command's output
```
- **Order:** hosts run in parallel; `--serial` does one at a time.
- **On a failed step:** that host stops, and its stdout and stderr are printed. The other hosts continue.
- **Verbosity:** `-vvv` streams every command's output as it runs.
- **Sudo:** `--use-sudo-password` prompts for sudo passwords; add `--same-sudo-password` to be asked only once.

## How the hard parts work
- **apt-listbugs gate:** after `apt update`, `apt list --upgradable` gives `pkg/newversion` pairs. Those go to `apt-listbugs -s critical,grave,serious list …`, which reports only bugs the new versions introduce (the same check its apt hook does).
  - It exits 0 even when it finds bugs, so the gate looks for its bug lines (` b1 - #123456 - …`).
  - If it finds any, it prints them and fails, which stops that host before the upgrade.
  - Then `apt upgrade` runs with `APT_LISTBUGS_FRONTEND=none`, so the hook doesn't prompt.
  - To let an upgrade through: `apt-mark hold PKG`, or set `listbugs=False` for the host.
- **Retried pulls:** `compose pull` is retried 6 times, 30 s apart. Every failure is retried: pyinfra's `_retry_until` only decides whether to retry *successful* runs, so it can't skip retries for permanent errors. Each failed attempt's output is printed.
- **Container check:** after upgrades and deploys, every container in the host's compose project must be `running`. Otherwise the step fails and prints the table. This catches containers that a Docker/containerd upgrade stopped without restarting.
- **Plan vs. action:** `apt update`/`upgrade` and `brew` are pyinfra operations with real change detection; `apt upgrade` simulates first and is a no-op when nothing would change. Everything else is a shell step, shown in the plan as always running.

## Before first use
Confirm the settings marked "confirm" in `inventory.py` (checkout paths and ssh users).
- **Ubuntu (celebrimbor):** skips the gate automatically, since apt-listbugs only covers Debian's bug tracker.
- **Debian:** each host needs `apt install apt-listbugs`, or the gate fails and says so.
