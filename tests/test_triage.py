"""Dependency-free checks for dag_doctor.triage.

    pytest -q            # or:  python tests/test_triage.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dag_doctor.triage import diagnose


def test_oom():
    d = diagnose("java.lang.OutOfMemoryError\nContainer killed on request. Exit code 137")
    assert d.category == "oom"
    assert d.confidence >= 0.6
    assert d.evidence


def test_missing_dependency():
    assert diagnose("ModuleNotFoundError: No module named 'pandas'").category == "missing_dependency"


def test_connection():
    assert diagnose("OperationalError: could not connect: Connection refused to db:5432").category == "connection"


def test_permission():
    assert diagnose("ClientError: Access Denied (403)").category == "permission"


def test_data_quality():
    assert diagnose("Failure in test not_null_orders_id ... dbt test failed").category == "data_quality"


def test_unknown_is_safe():
    d = diagnose("something totally unexpected happened")
    assert d.category == "unknown" and d.confidence == 0.0


if __name__ == "__main__":
    for _name, _fn in sorted(globals().items()):
        if _name.startswith("test_") and callable(_fn):
            _fn()
            print(f"ok  {_name}")
    print("all triage tests passed")
