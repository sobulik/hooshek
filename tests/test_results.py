import filecmp
import shutil

import pytest
import typer.testing

import hooshek.cli
from hooshek.exceptions import ValidationError
from hooshek.results.io import validate


@pytest.mark.parametrize("time", ("00:00:00.0", "23:59:59.9"))
def test_valid_finish_time(time):
    finish = [{"id": "1", "time": time}]
    assert validate(finish) == finish


@pytest.mark.parametrize(
    "time",
    (
        "00:00:0000",
        "00:00:00x1",
        "00:00:00.0\n",
        "24:00:00.0",
        "00:60:00.0",
        "00:00:60.0",
    ),
)
def test_invalid_finish_time(time):
    with pytest.raises(ValidationError, match="Finish file does not validate"):
        validate([{"id": "1", "time": time}])


@pytest.mark.parametrize("ext", ("yaml", "txt"))
def test_finish(fixture_path, tmp_path, monkeypatch, ext):
    for f in ("event.yaml", "clubs.yaml", "athletes.yaml", "start.yaml", "finish.yaml"):
        shutil.copy(fixture_path / f, tmp_path)
    monkeypatch.chdir(tmp_path)

    runner = typer.testing.CliRunner()
    result = runner.invoke(hooshek.cli.app, ["results"])

    assert result.exit_code == 0
    filename = "results." + ext
    assert filecmp.cmp(fixture_path / filename, tmp_path / filename, shallow=False)
