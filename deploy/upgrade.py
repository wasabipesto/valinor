"""OS package upgrades.

Linux: apt update -> apt-listbugs gate (Debian) -> apt upgrade -> report pending reboot
       -> check that every compose container is still running (a docker/containerd upgrade
          restarts the daemon, and on 2026-12-13 timbre's alloy did not come back).
macOS: brew update/upgrade, then restart node_exporter so the new version runs.
"""

from pyinfra import host
from pyinfra.facts.server import LinuxName
from pyinfra.operations import apt, brew, server

from tasks.apt_checks import LISTBUGS_GATE, REBOOT_CHECK
from tasks.common import check_containers, is_macos

if is_macos():
    brew.update(name="brew update")
    brew.upgrade(name="brew upgrade")
    server.shell(
        name="Restart node_exporter (picks up an upgraded binary)",
        commands=["launchctl kickstart -k system/net.valinor.node-exporter"],
        _sudo=True,
    )
else:
    apt_sudo = host.data.get("apt_sudo", True)

    apt.update(name="apt update", _sudo=apt_sudo)

    if host.get_fact(LinuxName) == "Debian" and host.data.get("listbugs", True):
        server.shell(name="apt-listbugs gate", commands=[LISTBUGS_GATE])

    apt.upgrade(
        name="apt upgrade",
        wait_for_lock=120,
        _sudo=apt_sudo,
        # the listbugs check already ran above; keep its apt hook from prompting
        _env={"APT_LISTBUGS_FRONTEND": "none"},
    )

    server.shell(name="Report pending reboot", commands=[REBOOT_CHECK])

    check_containers()
