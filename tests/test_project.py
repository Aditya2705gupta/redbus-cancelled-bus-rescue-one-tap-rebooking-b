import os
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import rescue  # noqa: E402
from generate_dataset import generate  # noqa: E402
from helpers import load, queries, run  # noqa: E402

needs_db = pytest.mark.skipif(not os.environ.get("DATABASE_URL") and not (Path(__file__).parent.parent / ".env").exists(),
                              reason="needs DATABASE_URL (Neon)")


def test_data_reproduces():
    data = Path(__file__).parent.parent / "data"
    generate()
    first = {p.name: p.read_text() for p in data.glob("*.csv")}
    generate()
    assert first == {p.name: p.read_text() for p in data.glob("*.csv")}


def test_queries_are_named():
    assert queries(), "sql/queries.sql has no '-- name:' queries"


@needs_db
def test_every_query_runs_on_neon_and_matches_python():
    generate()
    load()
    for name in queries():
        assert len(run(name)), f"{name} returned no rows"
    # The SQL eligibility rule and the Python ranking must count the same alternatives per cancelled trip.
    sql = run("rescue_eligibility").set_index("trip_id")
    py = rescue.rescue_table(rescue.load()).set_index("trip_id")
    assert (sql["n_alts"] == py["n_alts"]).all()
    assert (sql["seats_alts"] == py["seats_alts"]).all()
    # Same rising flags in SQL and pandas.
    sc = rescue.load()
    pd_rising = set(rescue.operator_scorecard(sc["trips"], sc["operators"]).query("rising")["operator"])
    assert set(run("operator_scorecard").query("rising")["operator"]) == pd_rising


# ---- Three hand-made scenarios, unlike the main data (PLAN.md) ----

OPS = pd.DataFrame({"operator_id": [1, 2, 3, 4], "operator": ["A", "B", "C", "D"], "primo": [0, 0, 0, 0],
                    "rating": [4.0] * 4, "on_time_pct": [80] * 4})


def trips(rows):
    """rows: (trip_id, operator_id, departure HH:MM, area, seat, fare, seats_left, cancelled, notice_h)."""
    df = pd.DataFrame(rows, columns=["trip_id", "operator_id", "dep", "boarding_area", "seat_type", "fare",
                                     "seats_left", "operator_cancelled", "cancel_notice_hours"])
    df["route"] = "X - Y"
    df["service_date"] = pd.Timestamp("2026-12-01")
    df["departure"] = pd.to_datetime("2026-12-01 " + df["dep"])
    return df


def scorecard(t, rising=()):
    return OPS.assign(rising=OPS["operator_id"].isin(rising))


def test_no_other_bus_means_refund_only():
    t = trips([(1, 1, "22:00", "North", "Sleeper", 800, 0, 1, 2.0)])
    assert rescue.alternatives(t.iloc[0], t, scorecard(t)).empty
    table = pd.DataFrame([{"notice_h": 2.0, "n_alts": 0, "passengers": 30, "rebooked_today": 3, "seats_alts": 0}])
    s = rescue.size(table)
    assert s["eligible"] == 0 and s["kept"] == 0


def test_same_area_beats_cheaper_bus_and_price_diff_is_right():
    t = trips([(1, 1, "22:00", "North", "Sleeper", 800, 0, 1, 1.0),    # passenger hears at 21:00
                (2, 2, "22:30", "North", "Sleeper", 950, 5, 0, None),   # same area, ₹150 more
                (3, 3, "22:30", "South", "Seater", 500, 9, 0, None),    # cheaper, other area and seat
                (4, 4, "23:00", "South", "Sleeper", 800, 2, 0, None),
                (5, 2, "21:00", "North", "Sleeper", 800, 2, 0, None),   # leaves before the passenger can get there
                (6, 3, "23:30", "South", "Seater", 600, 4, 0, None)])
    alts = rescue.alternatives(t.iloc[0], t, scorecard(t))
    assert list(alts["trip_id"])[0] == 2
    assert 5 not in set(alts["trip_id"])
    assert alts.set_index("trip_id").loc[2, "price_diff"] == 150
    assert alts.set_index("trip_id").loc[3, "price_diff"] == -300


def test_sold_out_excluded_and_rising_operator_flagged_below_equal_bus():
    t = trips([(1, 1, "22:00", "North", "Sleeper", 800, 0, 1, 1.0),
                (2, 2, "22:30", "North", "Sleeper", 800, 6, 0, None),   # rising operator
                (3, 3, "22:30", "North", "Sleeper", 800, 6, 0, None),   # identical bus, safe operator
                (4, 4, "22:30", "North", "Sleeper", 800, 0, 0, None)])  # sold out
    alts = rescue.alternatives(t.iloc[0], t, scorecard(t, rising=[2]))
    assert list(alts["trip_id"]) == [3, 2]
    assert bool(alts.set_index("trip_id").loc[2, "rising"])


def test_sizing_is_capped_by_seats_and_never_below_today():
    table = pd.DataFrame([{"notice_h": 3.0, "n_alts": 4, "passengers": 30, "rebooked_today": 3, "seats_alts": 5},
                          {"notice_h": 3.0, "n_alts": 4, "passengers": 10, "rebooked_today": 1, "seats_alts": 50}])
    s = rescue.size(table, take_up=0.4)
    assert s["rescue_rate"] == pytest.approx((5 + 4) / 40)     # 30 * 0.4 = 12, capped at 5 seats
    assert rescue.size(table, take_up=0.0)["rescue_rate"] == pytest.approx(s["today_rate"])


def test_ab_sample_size_known_value():
    # 10% -> 15%, alpha 0.05, power 0.8: the textbook answer is 686 per arm.
    assert rescue.ab_sample_size(0.10, 0.15) == 686
