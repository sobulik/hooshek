import filecmp
import shutil
import typing

import pydantic
import pytest
import typer.testing

import hooshek.cli
from hooshek.exceptions import ValidationError
from hooshek.results.repo import FinishEntryModel, FinishListModel, load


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


def test_valid_finish_model():
    entry = FinishEntryModel(id="1", time="00:03:11.1")
    model = FinishListModel([entry])
    assert len(model.root) == 1
    assert model.root[0].id == "1"
    assert model.root[0].time == "00:03:11.1"


def test_invalid_finish_time_format():
    with pytest.raises(pydantic.ValidationError):
        FinishEntryModel(id="1", time="00:03:11.00")


def test_invalid_finish_sec_format():
    with pytest.raises(pydantic.ValidationError):
        FinishEntryModel(id="1", time="00:03:61.0")


def test_invalid_finish_id_type():
    data: dict[str, typing.Any] = {"id": 1, "time": "00:03:11.1"}
    with pytest.raises(pydantic.ValidationError):
        FinishEntryModel(**data)


def test_invalid_finish_extra_field():
    data: dict[str, typing.Any] = {
        "id": "1",
        "time": "00:03:11.1",
        "extra": "bad",
    }
    with pytest.raises(pydantic.ValidationError):
        FinishEntryModel(**data)


def test_empty_finish_list():
    with pytest.raises(pydantic.ValidationError):
        FinishListModel([])


def test_duplicate_finish_ids():
    e1 = FinishEntryModel(id="1", time="00:03:11.1")
    e2 = FinishEntryModel(id="1", time="00:04:12.2")
    with pytest.raises(ValidationError, match="defined 2 times"):
        FinishListModel([e1, e2])


def test_load_finish_repo(monkeypatch, tmp_path):
    finish_yaml = tmp_path / "finish.yaml"
    finish_yaml.write_text(
        '- {id: "1", time: "00:03:11.1"}\n- {id: "2", time: "00:00:00.0"}\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    result = load()
    assert result == (
        {"id": "1", "time": "00:03:11.1"},
        {"id": "2", "time": "00:00:00.0"},
    )


def test_load_finish_repo_validation_error(monkeypatch, tmp_path):
    finish_yaml = tmp_path / "finish.yaml"
    finish_yaml.write_text(
        '- {id: "1", time: "invalid"}\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValidationError):
        load()
