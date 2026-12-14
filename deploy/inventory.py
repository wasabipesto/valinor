# pyinfra inventory for valinor hosts. Hostnames resolve over Tailscale MagicDNS.
#
# Per-host data (all optional):
#   ssh_user       login user; otherwise ~/.ssh/config / your local username
#   valinor_dir    path of the valinor checkout on the host (default /opt/valinor)
#   valinor_user   owner of that checkout, if different from ssh_user: git/compose run as this user via sudo
#   compose_name   compose file prefix (default: the inventory name, i.e. <name>-compose.yml)
#   container_cli  "docker" (default) or "podman"; rootless podman hosts also have the docker shim
#   apt_sudo       run apt with sudo (default True); set False when ssh_user is root
#   listbugs       run the apt-listbugs gate on Debian hosts (default True)
#
# Values marked "confirm" were not verified from ivory; check them before relying on them.

linux = [
    ("celebrimbor", {"valinor_dir": "/opt/valinor"}),  # Ubuntu 22.04; confirm valinor_dir
    ("shalash", {"valinor_dir": "/opt/valinor"}),  # seen in sudo logs (PWD=/opt/valinor)
    ("demoux", {"valinor_dir": "/opt/valinor"}),  # confirm
    ("eventeo", {"valinor_dir": "/opt/valinor"}),  # rootless podman as uid 1000; confirm valinor_dir
    ("timbre", {"valinor_dir": "/home/claude/valinor", "valinor_user": "claude"}),
    ("ivory", {"valinor_dir": "/home/claude/valinor", "valinor_user": "claude"}),
]

macos = [
    ("mayalaran", {"ssh_user": "justin", "valinor_dir": "/Users/justin/valinor"}),
]

# pailiah is being retired and is deliberately not listed.
