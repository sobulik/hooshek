import collections
import typing

import pydantic

from ..exceptions import ValidationError
from ..persistence import termtables, yaml
from ..util import util


class FinishEntryModel(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(extra="forbid", strict=True)

    id: str
    time: str = pydantic.Field(pattern=r"^[0-9]{2}:[0-5]\d:[0-5]\d\.\d$")


class FinishListModel(pydantic.RootModel[list[FinishEntryModel]]):
    root: list[FinishEntryModel] = pydantic.Field(min_length=1)

    @pydantic.model_validator(mode="after")
    def check_unique_ids(self) -> typing.Self:
        id_counter = collections.Counter(entry.id for entry in self.root)
        for entry_id, count in id_counter.items():
            if count > 1:
                raise ValidationError(
                    f"Finish file result for id {entry_id} defined {count} times"
                )
        return self


def load() -> tuple[dict[str, str], ...]:
    """return a tuple of finish times"""
    raw = yaml.load("finish.yaml")
    try:
        validated = FinishListModel.model_validate(raw)
    except pydantic.ValidationError as e:
        raise ValidationError(str(e)) from e
    return tuple(entry.model_dump() for entry in validated.root)


def dump(start, encoding_print):
    """write results"""
    o = {}
    o["name"] = start["name"]
    o["date"] = start["date"]
    o["races"] = []
    for race in start["evals"]:
        r = {}
        r["name"] = race["name"]
        r["desc"] = race["desc"]
        r["sex"] = race["sex"]
        r["distance"] = race["distance"]
        r["athletes"] = []
        first_one = (
            race["athletes"][0]
            if len(race["athletes"]) > 0 and hasattr(race["athletes"][0], "time")
            else None
        )
        for athlete in race["athletes"]:
            a = {}
            a["rank"] = athlete.rank if athlete.rank is not None else ""
            a["rank_sokol"] = (
                athlete.rank_sokol if athlete.rank_sokol is not None else ""
            )
            a["name"] = athlete.name
            a["surname"] = athlete.surname
            a["born"] = athlete.born
            a["club"] = athlete.club.abb15 if athlete.club is not None else ""
            a["start"] = athlete.start
            a["finish"] = (
                athlete.finish.strftime("%H:%M:%S")
                if athlete.finish is not None
                else ""
            )
            a["time"] = (
                util.format_delta(athlete.time) if athlete.time is not None else ""
            )
            a["diff"] = (
                util.format_delta(athlete.time - first_one.time)
                if athlete.time is not None and first_one is not None
                else ""
            )
            r["athletes"].append(a)
        o["races"].append(r)

    yaml.dump(o, "results.yaml")
    termtables.dump_finish(o, "results.txt", encoding_print)
