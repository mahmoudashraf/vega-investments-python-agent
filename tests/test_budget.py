from vega_agent.budget import UsageLedger


def test_usage_survives_restart_and_unknown_outcomes_remain_reserved(tmp_path):
    path = tmp_path / "usage.sqlite"
    ledger = UsageLedger(path, 3)
    assert ledger.reserve("one", 2)
    assert not ledger.reserve("two", 2)
    ledger.settle("one", 0.1)
    assert ledger.reserve("uncertain", 2)
    ledger.close()
    resumed = UsageLedger(path, 3)
    assert resumed.total() == 2.1
    assert not resumed.reserve("three", 1)
    resumed.close()
