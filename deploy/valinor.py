"""Apply the valinor repo to each host.

Linux: git pull -> compose pull (retried) -> compose up -d -> reload Alloy if alloy/ changed
       -> check that every compose container is running.
macOS: git pull -> reinstall the node_exporter LaunchDaemon if mayalaran/ changed.
"""

import shlex

from pyinfra.operations import server

from tasks.common import as_valinor_user, check_containers, compose, is_macos, valinor_dir

repo = shlex.quote(valinor_dir())
# The previous HEAD is kept in .git so the later steps can see what this pull changed.
prev = f"{repo}/.git/valinor-prev-head"

server.shell(
    name="git pull",
    commands=[
        f"git -C {repo} rev-parse HEAD > {prev}"
        f" && git -C {repo} pull --ff-only"
        f" && git -C {repo} log --oneline $(cat {prev})..HEAD"
    ],
    **as_valinor_user(),
)

if is_macos():
    plist = "net.valinor.node-exporter"
    server.shell(
        name="Reinstall node_exporter LaunchDaemon if mayalaran/ changed",
        commands=[
            f"if git -C {repo} diff --quiet $(cat {prev}) HEAD -- mayalaran/; then"
            "   echo 'mayalaran/ unchanged';"
            " else"
            f"   cp {repo}/mayalaran/{plist}.plist /Library/LaunchDaemons/"
            f" && chown root:wheel /Library/LaunchDaemons/{plist}.plist"
            f" && chmod 644 /Library/LaunchDaemons/{plist}.plist"
            f" && (launchctl bootout system/{plist} || true)"
            f" && launchctl bootstrap system /Library/LaunchDaemons/{plist}.plist"
            "   && echo 'node_exporter LaunchDaemon reinstalled';"
            " fi"
        ],
        _sudo=True,
    )
else:
    server.shell(
        name="Pull images",
        commands=[compose("pull")],
        # GHCR's shared rate limit (toomanyrequests) and registry hiccups clear within minutes.
        # Every failure is retried; each attempt's output is printed when it fails.
        _retries=6,
        _retry_delay=30,
        **as_valinor_user(),
    )

    server.shell(
        name="Start or update containers",
        commands=[compose("up -d")],
        **as_valinor_user(),
    )

    server.shell(
        name="Reload Alloy if alloy/ changed",
        commands=[
            f"if git -C {repo} diff --quiet $(cat {prev}) HEAD -- alloy/; then"
            "   echo 'alloy/ unchanged';"
            " else"
            f"   {compose('kill -s HUP alloy')} && echo 'alloy reloaded';"
            " fi"
        ],
        **as_valinor_user(),
    )

    check_containers()
