"""Shared helpers for the valinor deploys."""

import shlex

from pyinfra import host
from pyinfra.facts.server import Os, User
from pyinfra.operations import server


def is_macos() -> bool:
    return host.get_fact(Os) == "Darwin"


def valinor_dir() -> str:
    return host.data.get("valinor_dir", "/opt/valinor")


def as_valinor_user() -> dict:
    """Global args to run a command as the checkout owner when that differs from the ssh user."""
    user = host.data.get("valinor_user")
    if user and user != host.get_fact(User):
        return {"_sudo": True, "_sudo_user": user}
    return {}


def compose(args: str) -> str:
    """A compose command for this host's compose file, run from the checkout."""
    cli = host.data.get("container_cli", "docker")
    compose_file = f"{host.data.get('compose_name', host.name)}-compose.yml"
    return f"cd {shlex.quote(valinor_dir())} && {cli} compose -f {compose_file} {args}"


def check_containers():
    """Fail (and print the table) if any container in this host's compose project is not running.

    Catches containers that a docker/containerd upgrade stopped and that did not come back,
    like timbre's alloy on 2026-12-13.
    """
    server.shell(
        name="Check that every compose container is running",
        commands=[
            "out=$(" + compose("ps -a --format '{{.Name}} {{.State}} {{.Status}}'") + ") || exit 1\n"
            '[ -n "$out" ] || { echo "no containers in this compose project" >&2; exit 1; }\n'
            'printf "%s\\n" "$out"\n'
            'printf "%s\\n" "$out" | awk \'$2 != "running" {bad=1} END {exit bad}\''
        ],
        **as_valinor_user(),
    )
