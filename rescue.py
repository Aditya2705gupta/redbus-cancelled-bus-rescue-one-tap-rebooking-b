"""The rescue: rank alternative buses for a cancelled trip, then size what showing them could keep.

Run: python rescue.py  → prints the headline numbers and writes app/rescue.json for the prototype.
Reads data/*.csv with pandas. sql/queries.sql counts the same things on Neon; tests check they agree.
"""
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
TICKETS_FY26 = 141.5e6          # redBus tickets sold in FY26 (CapitalVia, via RESEARCH.md)

# The rule for the first version (from the idea): late cancellations on routes with enough alternatives.
MAX_NOTICE_H = 12
MIN_ALTS = 3
# Which buses count as an alternative: same route and night, leaving 1 h before to 4 h after the cancelled bus,
# and at least 30 minutes after the passenger hears about the cancellation, so they can get there.
WINDOW_H = (-1, 4)
REACH_H = 0.5
# Assumption: share of passengers shown 3 good buses on one screen who book one within 2 hours.
TAKE_UP = 0.40
# Rising cancellations: the last 21 days run at 2x+ the operator's earlier rate and at 3% or more.
RECENT_DAYS, RISING_X, RISING_MIN = 21, 2.0, 0.03
MDE = 0.05                      # smallest lift in rebooked-within-2h worth shipping, for the A/B size


def load():
    d = {n: pd.read_csv(ROOT / "data" / f"{n}.csv") for n in ("operators", "trips", "cancelled_bookings")}
    d["trips"]["departure"] = pd.to_datetime(d["trips"]["departure"])
    d["trips"]["service_date"] = pd.to_datetime(d["trips"]["service_date"])
    return d


def operator_scorecard(trips, operators):
    """Cancellation rate per operator, earlier vs the last 21 days, and the rising flag."""
    cut = trips["service_date"].max() - pd.Timedelta(days=RECENT_DAYS - 1)
    t = trips.assign(recent=trips["service_date"] >= cut)
    g = t.groupby("operator_id")
    s = pd.DataFrame({
        "trips": g.size(),
        "cancelled": g["operator_cancelled"].sum(),
        "rate_before": t[~t.recent].groupby("operator_id")["operator_cancelled"].mean(),
        "rate_recent": t[t.recent].groupby("operator_id")["operator_cancelled"].mean(),
    }).fillna(0)
    s["rate"] = s["cancelled"] / s["trips"]
    s["rising"] = (s["rate_recent"] >= RISING_MIN) & (s["rate_recent"] >= RISING_X * s["rate_before"])
    return operators.set_index("operator_id").join(s).reset_index()


def alternatives(trip, trips, scorecard):
    """Every bus a passenger of this cancelled trip could take instead, best first."""
    heard = trip["departure"] - pd.Timedelta(hours=float(trip["cancel_notice_hours"]))
    c = trips[(trips["route"] == trip["route"]) & (trips["service_date"] == trip["service_date"])
              & (trips["trip_id"] != trip["trip_id"]) & (trips["operator_cancelled"] == 0)
              & (trips["seats_left"] > 0) & (trips["operator_id"] != trip["operator_id"])]
    gap = (c["departure"] - trip["departure"]).dt.total_seconds() / 3600
    c = c[(gap >= WINDOW_H[0]) & (gap <= WINDOW_H[1]) & (c["departure"] >= heard + pd.Timedelta(hours=REACH_H))]
    c = c.merge(scorecard[["operator_id", "operator", "primo", "rating", "on_time_pct", "rising"]], on="operator_id")
    c["gap_h"] = (c["departure"] - trip["departure"]).dt.total_seconds() / 3600
    c["price_diff"] = c["fare"] - trip["fare"]
    c["same_area"] = c["boarding_area"] == trip["boarding_area"]
    c["same_seat"] = c["seat_type"] == trip["seat_type"]
    c["score"] = score(c)
    return c.sort_values(["score", "trip_id"], ascending=[False, True])


def score(c):
    """Fit for the stranded passenger. Points: getting there and sleeping/sitting as booked first, then reliability,
    then time and money. Weights are my judgement, chosen to be easy for ops to read and change."""
    return (3.0 * c["same_area"] + 1.5 * c["same_seat"] + 2.0 * (c["on_time_pct"] - 70) / 30
            - 0.5 * c["gap_h"].abs() - c["price_diff"].clip(lower=0) / 200 - 2.0 * c["rising"])


def rescue_table(d):
    """One row per cancelled trip: notice, passengers, how many alternatives, seats on them, rebooked today."""
    sc = operator_scorecard(d["trips"], d["operators"])
    b = d["cancelled_bookings"].groupby("trip_id").agg(passengers=("booking_id", "size"),
                                                       rebooked_today=("rebooked_2h_today", "sum"))
    rows = []
    for _, trip in d["trips"][d["trips"]["operator_cancelled"] == 1].iterrows():
        alts = alternatives(trip, d["trips"], sc)
        rows.append({"trip_id": trip["trip_id"], "route": trip["route"], "notice_h": float(trip["cancel_notice_hours"]),
                     "n_alts": len(alts), "seats_alts": int(alts["seats_left"].sum())})
    return pd.DataFrame(rows).merge(b, left_on="trip_id", right_index=True, how="left").fillna(0)


def size(t, max_notice=MAX_NOTICE_H, min_alts=MIN_ALTS, take_up=TAKE_UP):
    """Rebooked within 2 h: today vs with the rescue screen on eligible trips. Seats on the alternatives cap it."""
    elig = t[(t["notice_h"] <= max_notice) & (t["n_alts"] >= min_alts)]
    with_rescue = elig.apply(lambda r: max(r["rebooked_today"], min(r["passengers"] * take_up, r["seats_alts"])), axis=1)
    pax, pax_all = elig["passengers"].sum(), t["passengers"].sum()
    return {
        "cancelled_trips": len(t), "stranded": int(pax_all),
        "eligible_trips": len(elig), "eligible": int(pax),
        "today_rate": elig["rebooked_today"].sum() / pax if pax else 0.0,
        "rescue_rate": with_rescue.sum() / pax if pax else 0.0,
        "kept": float(with_rescue.sum() - elig["rebooked_today"].sum()),
    }


def ab_sample_size(p1, p2, z_a=1.96, z_b=0.8416):
    """Passengers per arm to detect p1 → p2 (two proportions, alpha 0.05 two-sided, power 0.8)."""
    pbar = (p1 + p2) / 2
    n = (z_a * math.sqrt(2 * pbar * (1 - pbar)) + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / (p2 - p1) ** 2
    return math.ceil(n)


def examples(d, sc, t):
    """One eligible cancellation per route for the phone mock, with its top 3 buses."""
    out = []
    trips = d["trips"].set_index("trip_id", drop=False)
    elig = t[(t["notice_h"] <= MAX_NOTICE_H) & (t["n_alts"] >= MIN_ALTS)]
    for route, grp in elig.groupby("route", sort=True):
        pick = grp.sort_values(["n_alts", "trip_id"], ascending=[False, True]).iloc[0]
        trip = trips.loc[pick["trip_id"]]
        op = sc.set_index("operator_id").loc[trip["operator_id"]]
        alts = alternatives(trip, d["trips"], sc).head(3)
        out.append({
            "trip_id": int(trip["trip_id"]), "route": route, "operator": op["operator"],
            "date": trip["service_date"].strftime("%a %d %b"), "departure": trip["departure"].strftime("%H:%M"),
            "boarding_area": trip["boarding_area"], "seat_type": trip["seat_type"], "fare": int(trip["fare"]),
            "notice_h": float(trip["cancel_notice_hours"]), "n_alts": int(pick["n_alts"]),
            "alts": [{"operator": a["operator"], "departure": a["departure"].strftime("%H:%M"),
                      "boarding_area": a["boarding_area"], "seat_type": a["seat_type"], "fare": int(a["fare"]),
                      "price_diff": int(a["price_diff"]), "seats_left": int(a["seats_left"]), "primo": bool(a["primo"]),
                      "rating": float(a["rating"]), "on_time_pct": int(a["on_time_pct"]), "rising": bool(a["rising"]),
                      "same_area": bool(a["same_area"])} for _, a in alts.iterrows()],
        })
    return out


def trip_rows(d, sc, t):
    """Every cancelled trip with its operator, time and top 3 alternatives, for the team view's drill-down table."""
    trips = d["trips"].set_index("trip_id", drop=False)
    ops = sc.set_index("operator_id")
    out = []
    for _, r in t.sort_values("trip_id").iterrows():
        trip = trips.loc[r["trip_id"]]
        alts = alternatives(trip, d["trips"], sc).head(3)
        out.append({
            "trip_id": int(trip["trip_id"]), "route": trip["route"], "operator": ops.loc[trip["operator_id"], "operator"],
            "date": trip["service_date"].strftime("%Y-%m-%d"), "departure": trip["departure"].strftime("%H:%M"),
            "boarding_area": trip["boarding_area"], "seat_type": trip["seat_type"], "fare": int(trip["fare"]),
            "notice_h": float(r["notice_h"]), "n_alts": int(r["n_alts"]), "seats_alts": int(r["seats_alts"]),
            "passengers": int(r["passengers"]), "rebooked_today": int(r["rebooked_today"]),
            "alts": [{"operator": a["operator"], "departure": a["departure"].strftime("%H:%M"),
                      "boarding_area": a["boarding_area"], "seat_type": a["seat_type"], "fare": int(a["fare"]),
                      "price_diff": int(a["price_diff"]), "seats_left": int(a["seats_left"]),
                      "rating": float(a["rating"]), "on_time_pct": int(a["on_time_pct"]), "rising": bool(a["rising"]),
                      "same_area": bool(a["same_area"])} for _, a in alts.iterrows()],
        })
    return out


def main():
    d = load()
    sc = operator_scorecard(d["trips"], d["operators"])
    t = rescue_table(d)
    s = size(t)
    sold = int(d["trips"]["seats_sold"].sum())
    per_ticket = s["kept"] / sold                      # tickets kept per ticket sold, in the sample
    s.update({
        "tickets_sold": sold, "trips": len(d["trips"]),
        "stranded_share": s["stranded"] / sold,
        "kept_per_year": per_ticket * TICKETS_FY26,
        # Sized for the smallest lift worth shipping (+5 points), not the assumed one, so the test is not underpowered.
        "ab_per_arm": ab_sample_size(s["today_rate"], s["today_rate"] + MDE),
        "avg_pax": s["eligible"] / s["eligible_trips"],
        "rising_ops": int(sc["rising"].sum()),
    })
    s["ab_trips_per_arm"] = math.ceil(s["ab_per_arm"] / s["avg_pax"])
    out = {
        "summary": s,
        "rule": {"max_notice_h": MAX_NOTICE_H, "min_alts": MIN_ALTS, "take_up": TAKE_UP, "tickets_fy26": TICKETS_FY26},
        # Per cancelled trip, for the team view to recompute: [notice_h, n_alts, passengers, rebooked_today, seats_alts]
        "cells": t[["notice_h", "n_alts", "passengers", "rebooked_today", "seats_alts"]].astype(float).values.tolist(),
        "scorecard": sc[sc["cancelled"] > 0].sort_values(["rate_recent", "rate"], ascending=False).head(8)[
            ["operator", "trips", "cancelled", "rate", "rate_before", "rate_recent", "rising"]].to_dict("records"),
        "examples": examples(d, sc, t),
        "trips": trip_rows(d, sc, t),
    }
    (ROOT / "app" / "rescue.json").write_text(json.dumps(out, default=lambda v: v.item() if hasattr(v, "item") else str(v)))
    print(f"{s['trips']} departures, {s['cancelled_trips']} cancelled by the operator, {s['stranded']} passengers stranded "
          f"({100 * s['stranded_share']:.2f}% of {sold} tickets)")
    print(f"eligible (<= {MAX_NOTICE_H} h notice, >= {MIN_ALTS} alternatives): {s['eligible_trips']} trips, "
          f"{s['eligible']} passengers ({100 * s['eligible'] / s['stranded']:.1f}% of stranded)")
    print(f"rebooked on redBus within 2 h: today {100 * s['today_rate']:.1f}% -> with rescue {100 * s['rescue_rate']:.1f}% "
          f"(take-up {TAKE_UP:.0%}); {s['kept']:.0f} passengers kept in the sample")
    print(f"at {TICKETS_FY26 / 1e6:.1f} M tickets a year: about {s['kept_per_year']:,.0f} tickets kept on redBus")
    print(f"rising-cancellation operators: {s['rising_ops']}")
    print(f"A/B: {s['ab_per_arm']} passengers per arm to see +{MDE:.0%} points "
          f"(about {s['ab_trips_per_arm']} cancelled trips per arm)")
    return out


if __name__ == "__main__":
    main()
