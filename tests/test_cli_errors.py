import subprocess
import sys
from pathlib import Path


def test_duplicate_club_id_exits_without_traceback(tmp_path: Path):
    (tmp_path / "clubs.yaml").write_text(
        'version: "1.0"\n'
        "clubs:\n"
        "  - {id: ABCD, name: First, abb15: F}\n"
        "  - {id: ABCD, name: Second, abb15: S}\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, "-m", "hooshek.cli", "clubs"],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        "Error: Clubs file club id ABCD defined 2 times"
    ]
