"""Exercise the native image in a clean working directory."""
from pathlib import Path
import subprocess
import sys
import tempfile


def check(exe, folder, argument, status=0):
    result = subprocess.run([exe, argument], cwd=folder, capture_output=True,
                            text=True, encoding="utf-8", timeout=30)
    if result.returncode != status:
        raise RuntimeError((argument, result.returncode, result.stderr))
    return result.stdout


def test(exe):
    inventory = Path(__file__).with_name("resources.tsv").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        if check(exe, root, "--list") != inventory:
            raise RuntimeError("Inventory differs from resources.tsv")
        for protocol in ("rokori:", "syblox:"):
            check(exe, root, protocol, 3)
        check(exe, root, "invalid", 2)
        (root / "AppSettings.xml").write_text("<Settings><BaseUrl>https://example.org</BaseUrl></Settings>")
        first = root / inventory.split("\t")[0]
        first.parent.mkdir(parents=True)
        first.write_bytes(b"fixture")
        report = check(exe, root, "--compare")
        if "BaseUrl: https://example.org" not in report or "unknown: 1, unavailable: 148" not in report:
            raise RuntimeError(report)
        if first.read_bytes() != b"fixture":
            raise RuntimeError("Fixture changed")
    print("Inventory, protocol, settings and read-only comparison checks passed.")


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve())
