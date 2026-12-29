# AGENTS.md

Guidance for AI coding agents working in the **hooshek** repository.

## 1. Project Overview and Purpose

**Hooshek** (`v2.0`) is a Python CLI application for managing time-based sport competitions, primarily cross-country skiing and running events (e.g., *Skuhrovská lyže*, *Skuhrovská steeplechase*, *Setkání mistrů*).

Core capabilities exposed via the `hooshek` CLI (`hooshek.cli:main`):
- `clubs` — Load and print registered clubs from `clubs.yaml`.
- `athletes` — Sort `athletes.yaml` (by birth year descending, sex, surname) to `athletes-sorted.yaml`, or anonymize names into a target file with `--shuffle`.
- `import-athletes <file>` — Import/update athletes from CSV (`<surname>,<name>,<f|m>,<year_of_birth>,<club>`) into `athletes-with-imported.yaml`.
- `assign-bibs` — Deterministically assign bib numbers (`1+` red bibs for younger athletes, `101+` black bibs skipping `25` and `235` for older athletes) into `athletes-with-bibs.yaml`.
- `startlist` — Generate mass-start or interval-start lists (`start.yaml`, `start.txt`, and club-grouped `start-clubs.txt`).
- `results` — Evaluate finish times (`finish.yaml`) against `start.yaml` by age/sex categories (including Sokol club sub-rankings) and output `results.yaml` and `results.txt`.
- `export-slcr` — Export event results to `slcr-export.json` in SLČR (Czech Ski Association) format.

## 2. Technology Stack and Frameworks

- **Language:** Python `>=3.11` (CI tests `3.11`–`3.15`, plus `3.16` with `continue-on-error`).
- **CLI Framework:** `typer>=0.27.2`.
- **Data Validation:** `pydantic>=2.13.4` (for `event.yaml`, `clubs.yaml`, `athletes.yaml`) and `cerberus~=1.3.5` (for `finish.yaml` in `src/hooshek/results/io.py`).
- **Serialization & Formatting:** `pyyaml>=6.0.2` (`safe_load` / `safe_dump`), `termtables>=0.2.4` (formatted `.txt` tables), stdlib `json` and `csv`.
- **Packaging & Build:** `uv` with `uv_build` (`>=0.13.4, <0.14`).
- **Quality & Testing:** `ruff>=0.15.18` (lint + format), `ty>=0.0.51` (type checker), `pytest>=9.0.3` (test runner).

## 3. Project Folder Structure

```text
.
├── .github/
│   ├── actions/                  # Composite actions: setup-uv, sync-uv, setup-sync
│   └── workflows/
│       ├── ci.yml                # Lint, typecheck, and Python 3.11–3.16 test matrix
│       └── security.yml          # uv audit, CodeQL (Python & Actions), Trivy fs scan
├── src/hooshek/
│   ├── cli.py                    # Typer app, all CLI commands, main() error boundary
│   ├── exceptions.py             # HooshekError, ValidationError, InvalidStateError
│   ├── athletes/
│   │   ├── athlete.py            # Frozen dataclass Athlete
│   │   └── repo.py               # Pydantic AthleteModel/AthletesModel + load/dump
│   ├── clubs/
│   │   ├── club.py               # Frozen dataclass Club
│   │   └── repo.py               # Pydantic ClubModel/ClubsModel + load
│   ├── event/
│   │   ├── event.py              # Frozen dataclasses Event, EventInterval, Race, RaceInterval, RaceEvaluation
│   │   └── repo.py               # Pydantic EventModel10/EventModel11 discriminated union + load
│   ├── persistence/
│   │   ├── json.py               # JSON dump with ISO date/datetime serialization
│   │   ├── termtables.py         # Formatted start.txt and results.txt table writers
│   │   └── yaml.py               # yaml.safe_load / yaml.safe_dump wrappers
│   ├── results/
│   │   ├── category.py           # Category evaluation, finish time & rank calculation
│   │   └── io.py                 # finish.yaml Cerberus validation + results.yaml/results.txt dump
│   ├── startlist/
│   │   └── io.py                 # start.yaml load + start.yaml/start.txt dump
│   └── util/
│       └── util.py               # parseTime() and format_delta()
├── tests/
│   ├── conftest.py               # project_path and parameterized fixture_path fixtures
│   ├── data/<event-fixture>/     # Golden-file test fixtures (YAML, TXT, CSV, JSON)
│   └── test_*.py                 # Unit tests (models/repos) and CLI integration tests
├── Makefile                      # `make check` and `make fix`
├── pyproject.toml                # Project metadata, dependencies, dependency-groups, script entry
└── uv.lock                       # Locked dependency graph
```

## 4. Coding Conventions and Naming Standards

- **Formatting & Linting:** Follow `ruff` defaults (`pyproject.toml` has no custom overrides). Use double quotes, 4-space indentation, and sorted imports.
- **Type Annotations:** Checked with `ty`. Use Python 3.11+ union syntax (`str | None`), `typing.Literal`, `typing.Annotated`, and `typing.Self`.
- **Immutable Domain Objects:** Domain classes (`Athlete`, `Club`, `Event`, `Race`, `EventInterval`, `RaceInterval`, `RaceEvaluation`) use `@dataclasses.dataclass(frozen=True, slots=True)`. Update instances via `dataclasses.replace(...)`.
- **Strict Pydantic Models:** Repository schemas use `pydantic.ConfigDict(extra="forbid", strict=True)` with `pydantic.Field(...)` constraints. Cross-field and uniqueness validations use `@pydantic.model_validator(mode="after")` and raise `hooshek.exceptions.ValidationError`.
- **Naming:**
  - Modules, functions, variables: `snake_case` (note a few legacy camelCase locals like `idCounter`, `raceAths`, `isFirst`, `parseTime` exist; prefer `snake_case` for new code).
  - Classes & Pydantic models: `PascalCase` (`Athlete`, `AthleteModel`, `EventModel11`).
  - CLI commands: `kebab-case` for multi-word commands (`import-athletes`, `assign-bibs`, `export-slcr`).
- **Locale / Domain Strings:** Output headers (`Kategorie:`, `Trať:`, `jméno`, `nar.`, `klub`, `čas`, `ztráta`) and SLČR style values (`"Přespolní běh"`, `"klasicky"`, `"volně"`) are in Czech.

## 5. Architectural Patterns and Design Decisions

- **CWD-Based File I/O:** Commands operate on fixed filenames in the current working directory (`event.yaml`, `clubs.yaml`, `athletes.yaml`, `finish.yaml` -> `start.yaml`, `start.txt`, `start-clubs.txt`, `results.yaml`, `results.txt`, `slcr-export.json`, `athletes-*.yaml`).
- **Layered Separation:**
  - `*/repo.py` handles YAML loading, schema validation, and mapping into immutable domain dataclasses.
  - `persistence/` isolates file format details (`yaml.py`, `json.py`, `termtables.py`).
  - `cli.py` orchestrates workflows and catches `HooshekError` in `main()`, printing `Error: <message>` to `stderr` and exiting with code `1`.
- **Versioned Event Schemas:** `EventModel` in `event/repo.py` is a discriminated union on `version` (`"1.0"` -> `EventModel10`, `"1.1"` -> `EventModel11` with `location`, `organizer`, `slcr_event_id`, `style`).
- **Effective Competition Year:** `Event.eff_year` returns `date.year - 1` when `date.month < 7`, otherwise `date.year` (winter ski season convention).
- **Encoding Support:** `start.txt`, `start-clubs.txt`, and `results.txt` respect `event.encoding_print` (defaults to `"utf-8"`, fixtures also use `"utf_8_sig"`). YAML and JSON outputs use `"utf-8"`.
- **Deterministic Bib Assignment:** `assign-bibs` hashes `f"{athlete.name}{athlete.surname}{event.date}"` with MD5 to order athletes reproducibly within each race before assigning bib numbers.

## 6. Dependencies and Package Management

- Managed exclusively with **`uv`** and **`uv.lock`**.
- **Runtime dependencies** (`pyproject.toml`): `cerberus~=1.3.5`, `pydantic>=2.13.4`, `pyyaml>=6.0.2`, `termtables>=0.2.4`, `typer>=0.27.2`.
- **Dependency groups:**
  - `lint`: `ruff>=0.15.18`
  - `test`: `pytest>=9.0.3`
  - `typechecker`: `ty>=0.0.51`
- Install all groups locally with:
  ```bash
  uv sync --locked --all-groups
  ```
- Always invoke tools with `uv run --no-sync ...` so `uv.lock` and the environment are not unexpectedly modified.

## 7. Build, Run, and Test Commands

- **Run full check suite (lint, format, types, tests):**
  ```bash
  make check
  ```
  *(Runs `uv run --no-sync ruff check`, `uv run --no-sync ruff format --check`, `uv run --no-sync ty check`, `uv run --no-sync pytest`.)*
- **Auto-fix lint and formatting:**
  ```bash
  make fix
  ```
- **Run individual checks:**
  ```bash
  uv run --no-sync ruff check src tests
  uv run --no-sync ruff format --check src tests
  uv run --no-sync ty check
  uv run --no-sync pytest
  ```
- **Run the CLI** (inside a directory containing `event.yaml`, `clubs.yaml`, `athletes.yaml`, etc.):
  ```bash
  uv run --no-sync hooshek startlist
  uv run --no-sync hooshek results
  uv run --no-sync hooshek assign-bibs
  uv run --no-sync hooshek export-slcr
  ```

## 8. Code Quality and Testing Requirements

- **CI Gate (`.github/workflows/ci.yml`):** Every push runs `ruff check`, `ruff format --check`, `ty check`, and `pytest` across Python `3.11`–`3.15`.
- **Testing Patterns:**
  - Isolate CWD-based CLI/repo tests using `tmp_path` and `monkeypatch.chdir(tmp_path)`.
  - CLI integration tests use `typer.testing.CliRunner` against `tests/data/*` fixtures via `fixture_path` (`tests/conftest.py`) and assert exact byte-for-byte matches with `filecmp.cmp(..., shallow=False)`.
  - Unit tests cover Pydantic model validation, `extra="forbid"` / `strict=True` rejections, duplicate ID/key `ValidationError`s, and repository `load`/`dump` behavior.

## 9. Security Best Practices

- **Automated Security Scans (`.github/workflows/security.yml`):**
  - `uv audit` checks `uv.lock` for known vulnerabilities.
  - **CodeQL** analyzes Python and GitHub Actions code.
  - **Trivy** scans the filesystem (`CRITICAL,HIGH,MEDIUM` severities fail CI).
- **Safe Deserialization:** Always use `yaml.safe_load` / `yaml.safe_dump` (via `hooshek.persistence.yaml`). Never use `yaml.load` or `eval`/`exec`.
- **Strict Input Validation:** Validate all external YAML/CSV data through strict schemas (`extra="forbid"`, `strict=True`, regexes, bounds, uniqueness checks) before processing.
- **Hashing:** `hashlib.md5` in `assign-bibs` is only for deterministic non-cryptographic bib ordering; never use MD5 or weak hashes for security-sensitive purposes.

## 10. Important Rules and Constraints for Future AI Tasks

1. **Preserve Golden-File Outputs:** `tests/data/*` fixtures (`start.yaml`, `start.txt`, `start-clubs.txt`, `results.yaml`, `results.txt`, `slcr-export.json`, `athletes-sorted.yaml`, `athletes-with-bibs.yaml`) are compared byte-for-byte in `pytest`. Do not alter formatting, whitespace, encoding, or sort stability unless explicitly requested.
2. **Maintain Backward Compatibility:** Keep both `EventModel10` (`"1.0"`) and `EventModel11` (`"1.1"`) working, as well as `encoding_print` support (`utf-8` / `utf_8_sig`).
3. **Use Domain Exceptions:** Raise `ValidationError` or `InvalidStateError` from `hooshek.exceptions` for domain/validation failures—never raw `sys.exit()` or uncaught `pydantic.ValidationError` escaping repository boundaries.
4. **Do Not Modify Unrelated Infrastructure:** Leave `tests/data/*` untouched unless the task specifically targets them.
5. **Verify Before Finishing:** Always run `uv run --no-sync ruff check src tests`, `uv run --no-sync ruff format --check src tests`, `uv run --no-sync ty check`, and `uv run --no-sync pytest` after any code or config change.
