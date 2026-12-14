"""Shell checks used by upgrade.py."""

# apt-listbugs only reads bug reports for versions that would be installed; "list pkg/version"
# reports bugs introduced by that version (the same check its apt hook does). It exits 0 even
# when bugs are found, so the gate fails on the bug lines it prints (" b1 - #123456 - title").
LISTBUGS_GATE = r"""
set -eu
upgradable=$(apt list --upgradable 2>/dev/null | awk -F'[/ ]' 'NR > 1 && NF {print $1 "/" $3}')
if [ -z "$upgradable" ]; then
    echo "No upgradable packages"
    exit 0
fi
echo "Upgradable:"
echo "$upgradable" | sed 's/^/  /'
if ! command -v apt-listbugs >/dev/null; then
    echo "apt-listbugs is not installed: apt install apt-listbugs, or set listbugs=False for this host" >&2
    exit 2
fi
if ! report=$(apt-listbugs -q -s critical,grave,serious list $upgradable 2>&1); then
    echo "$report" >&2
    echo "apt-listbugs could not check the bug tracker" >&2
    exit 3
fi
if printf '%s\n' "$report" | grep -Eq '^ b[0-9]+ - #[0-9]+ - '; then
    echo "$report" >&2
    echo "apt-listbugs found critical/grave/serious bugs in the new versions; stopping this host." >&2
    echo "Hold the package (apt-mark hold PKG) and rerun, or set listbugs=False to override." >&2
    exit 1
fi
echo "No critical/grave/serious bugs reported for these versions"
"""

REBOOT_CHECK = r"""
if [ -f /var/run/reboot-required ]; then
    pkgs=$(sort -u /var/run/reboot-required.pkgs 2>/dev/null | sort -V)
    echo "REBOOT REQUIRED by $(printf '%s\n' "$pkgs" | grep -c .) package(s), latest:"
    printf '%s\n' "$pkgs" | tail -3 | sed 's/^/  /'
fi
running=$(uname -r)
newest=$(ls -1 /boot/vmlinuz-* 2>/dev/null | sed 's|/boot/vmlinuz-||' | sort -V | tail -1)
if [ -n "$newest" ] && [ "$newest" != "$running" ]; then
    echo "Running kernel $running, newest installed $newest: reboot to use it"
fi
true
"""
