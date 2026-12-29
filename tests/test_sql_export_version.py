# Proposed fixture: pending owner review
"""An exported SQL case keeps the engine version its report recorded."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from isitright.core.evidence import EvalCase
from isitright.packs.sql import CheckConfig, check
from isitright.packs.sql.replaying import export_eval_cases, rerun_eval_case

BIGQUERY = {
    "reference_sql": "SELECT COUNT(*) AS n FROM t",
    "candidate_sql": "SELECT COUNT(v) AS n FROM t",
    "dialect": "bigquery",
    "ddl": "CREATE TABLE t (id INT64 NOT NULL, v INT64)",
}


def _sqlite(tmp_path: Path) -> dict[str, object]:
    path = tmp_path / "data.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v INTEGER)")
        connection.execute("INSERT INTO t VALUES (1, 1)")
    connection.close()
    return {
        "database": path,
        "reference_sql": "SELECT COUNT(*) AS n FROM t",
        "candidate_sql": "SELECT COUNT(v) AS n FROM t",
    }


@pytest.mark.parametrize("engine", ["sqlite", "duckdb"])
def test_an_exported_case_records_the_version_its_report_recorded(
    engine: str, tmp_path: Path
) -> None:
    queries = _sqlite(tmp_path) if engine == "sqlite" else BIGQUERY
    report = check(**queries, config=CheckConfig(minimization_max_attempts=0))  # type: ignore[arg-type]
    (case,) = export_eval_cases(report)
    # through JSON, as `sql export` writes it and a caller reads it back
    case = EvalCase.model_validate(json.loads(case.model_dump_json()))
    recorded = report.execution_fidelity.engine
    assert case.payload["engine_version"] == recorded

    result = rerun_eval_case(case)

    assert result["reproduced"] is True
    assert result["recorded_engine_version"] == recorded
    assert result["version_matches"] is True, (recorded, result["engine_version"])

    other = case.model_copy(update={"payload": {**case.payload, "engine_version": "Engine 0.0"}})
    assert rerun_eval_case(other)["version_matches"] is False

    without = {k: v for k, v in case.payload.items() if k != "engine_version"}
    old = rerun_eval_case(case.model_copy(update={"payload": without}))  # exported before this
    assert old["reproduced"] is True
    assert (old["recorded_engine_version"], old["version_matches"]) == (None, False)
