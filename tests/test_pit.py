import pandas as pd
import pytest

from common.pit import LookAheadError, as_of, assert_no_look_ahead, latest_as_of


@pytest.fixture
def filings() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "issuer": ["A", "A", "B", "B"],
            "leverage": [3.0, 3.5, 2.0, 2.4],
            "available_at": pd.to_datetime(
                ["2024-02-15", "2024-05-10", "2024-03-01", "2024-08-01"]
            ),
        }
    )


def test_as_of_excludes_future_rows(filings):
    out = as_of(filings, "2024-04-01")
    assert out["leverage"].tolist() == [3.0, 2.0]


def test_as_of_is_inclusive_at_boundary(filings):
    assert len(as_of(filings, "2024-05-10")) == 3


def test_latest_as_of_picks_most_recent_available_per_key(filings):
    out = latest_as_of(filings, "2024-06-01", key="issuer").set_index("issuer")
    assert out.loc["A", "leverage"] == 3.5
    assert out.loc["B", "leverage"] == 2.0


def test_assert_no_look_ahead_passes_on_clean_data(filings):
    clean = filings.assign(decision_at=filings["available_at"] + pd.Timedelta(days=1))
    assert_no_look_ahead(clean)


def test_assert_no_look_ahead_raises_on_leak(filings):
    leaky = filings.assign(decision_at=pd.Timestamp("2024-04-01"))
    with pytest.raises(LookAheadError, match="2 row"):
        assert_no_look_ahead(leaky)
