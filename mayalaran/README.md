# mayalaran (macOS, Apple M4)

Mac mini on the home LAN, reachable over Tailscale (`100.83.214.66`). It runs node_exporter natively instead of in compose:

- **No container engine.** There's no Docker Desktop, OrbStack or Colima, only the Docker CLI.
- **A container would measure the wrong machine.** On macOS, containers run inside a Linux VM, so a node-exporter container would report the VM, not the Mac.

It only collects metrics. Nothing ships logs to Loki: there's no journald, no containers, and the macOS unified log is mostly AirPlay/WiFi noise.

## What gets collected
node_exporter's darwin collectors:
- CPU, load, memory and swap
- filesystems, disk I/O and network
- boot time, OS and uname info
- thermal throttling (`node_cpu_scheduler_limit` and related)

It does **not** cover Apple GPU, Neural Engine or power draw.

## Install
```sh
brew install node_exporter                      # Homebrew core, same version as the compose hosts
git clone https://github.com/wasabipesto/valinor ~/valinor
sudo cp ~/valinor/mayalaran/net.valinor.node-exporter.plist /Library/LaunchDaemons/
sudo chown root:wheel /Library/LaunchDaemons/net.valinor.node-exporter.plist
sudo chmod 644 /Library/LaunchDaemons/net.valinor.node-exporter.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/net.valinor.node-exporter.plist
curl -s http://100.83.214.66:9100/metrics | head
```
- **Why not `brew services`:** that would be a login-time agent, and mayalaran has no auto-login, so it wouldn't run after a reboot. Homebrew's service also has `keep_alive false`, so if it starts before Tailscale it fails and stays down.
- **This LaunchDaemon instead:** it starts at boot as `justin`, binds only to the tailnet address, and retries every 30 s.
- **Prometheus:** add `mayalaran.neon-locrian.ts.net:9100` to the `node` job in Prometheus on shalash. That config isn't in this repo.

## Update / restart / remove
```sh
brew upgrade node_exporter && sudo launchctl kickstart -k system/net.valinor.node-exporter
sudo launchctl bootout system/net.valinor.node-exporter && sudo rm /Library/LaunchDaemons/net.valinor.node-exporter.plist
```
Renovate doesn't track Homebrew; `brew upgrade` keeps it current. If the tailnet IP ever changes, edit the plist, then run `bootout` and `bootstrap` again.

Logs: `/opt/homebrew/var/log/node_exporter.log`.
