import pytest

DagBag = pytest.importorskip("airflow.models").DagBag


def test_dags_load():
    bag = DagBag("dags", include_examples=False)
    assert not bag.import_errors
    assert {"jobguard_daily", "jobguard_train"} <= set(bag.dag_ids)
