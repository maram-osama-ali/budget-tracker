"""Assemble docs/final_report.md from the members' sections.

Each member writes docs/<name>_phase5_section.md. Run this script from anywhere
whenever a section is added or changed:

    python docs/build_final_report.py

A section that does not exist yet is replaced by a clearly marked placeholder.
"""
import os

DOCS = os.path.dirname(os.path.abspath(__file__))

MEMBERS = [
    ("Member 1", "Aya Arafa", "aya_phase5_section.md"),
    ("Member 2", "Maram Osama", "maram_phase5_section.md"),
    ("Member 3", "Eman Eltabaai", "eman_phase5_section.md"),
    ("Member 4", "Hager Ahmed", "hager_phase5_section.md"),
]

FRONT = """# BridgeBudget — Final Report (Phase 5)

Shared Expense & Budget Tracker — CSAI 203 course project.

| Name | ID |
|---|---|
| Eman Eltabaai | 202401835 |
| Hager Ahmed | 202400807 |
| Aya Arafa | 202401194 |
| Maram Osama | 202402447 |

## 1. Overview

BridgeBudget lets a person record personal expenses and income, set monthly budget limits, and share bills inside groups: members split a bill in four ways, see who owes whom, settle debts, and get dashboards, reports and notifications. It is a Flask web application that follows the MVC pattern and stores its data in CSV files.

## 2. Work split and requirements

| Member | Phase 4 | Phase 5 requirements | Extra tasks |
|---|---|---|---|
| Aya | FR-01, FR-02, FR-03 | FR-12 Balances, FR-15 Quick settlement | Dockerfile, `.env.example`, NFR-2 and NFR-5 proof, 3 unit tests |
| Maram | FR-04, FR-05, FR-06 | FR-11 Dashboard, FR-13 Filters, FR-19 Recurring | NFR-1 proof, 3 unit tests |
| Eman | FR-07, FR-08, FR-10 | FR-09 Shared bill, FR-18 Split methods | GitHub Actions workflow, final report, NFR-3 proof, 3 unit tests |
| Hager | FR-17, FR-20, FR-21 | FR-14 Budget limits, FR-16 Reports, FR-22 Export | NFR-4 proof, 3 unit tests |

## 3. Architecture and design patterns

* **MVC**: models and repositories (`src/models`, `src/repositories`), Jinja2 views (`src/templates`) and one Flask Blueprint per feature area (`src/controllers`).
* **Singleton**: `FileManager` is the only class that opens CSV files.
* **Repository and Factory**: one repository per data file; controllers and services ask `RepositoryFactory.get_repository("<name>")` for it.
* **Strategy**: the four split methods of FR-18 are interchangeable classes behind `SplitCalculator`.

## 4. Testing and continuous integration

All tests run with one command from the project root (`pytest`; `pytest.ini` points to `tests/` and `src/`). The GitHub Actions workflow `.github/workflows/ci.yml` installs the dependencies, runs the tests with coverage on every push and pull request and then builds the Docker image. The sections below hold each member's test tables and the proof of their non-functional requirement.

---
"""


def main():
    parts = [FRONT]
    for label, name, filename in MEMBERS:
        path = os.path.join(DOCS, filename)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                parts.append(f.read().rstrip() + "\n\n---\n")
        else:
            parts.append(
                f"# Final Report — {label} section ({name})\n\n"
                f"> **Section not added yet.** {name} writes `docs/{filename}`; "
                "run `python docs/build_final_report.py` again afterwards.\n\n---\n"
            )
    out = os.path.join(DOCS, "final_report.md")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
