"""Synthetic bus departures, operator cancellations and the passengers they strand. Fixed seed, so it reproduces.

Not redBus data. Shaped to public facts where they exist (RESEARCH.md and research/teardown.md):
- Primo buses and operator ratings appear on result cards (Google Play listing, teardown 10_results_scroll).
- A Delhi-Jaipur seat cost ₹349 in the teardown; other fares are set around that level.
- Late operator cancellation is the top complaint theme (App Store reviews, Top5India, Vouchmeter).
Everything else below (cancellation rates, notice hours, occupancy, today's rebooking rate) is my assumption.
"""
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 42
DATA = Path(__file__).parent / "data"
START, DAYS = date(2026, 10, 19), 56          # 8 weeks of service dates

# Five busy routes, three boarding areas each at the origin, and a seater fare level (₹).
ROUTES = {
    "Delhi - Jaipur": (["Kashmere Gate", "Dhaula Kuan", "Anand Vihar"], 420),
    "Bengaluru - Chennai": (["Majestic", "Silk Board", "Electronic City"], 560),
    "Mumbai - Pune": (["Dadar", "Sion", "Vashi"], 380),
    "Hyderabad - Vijayawada": (["Ameerpet", "LB Nagar", "Kukatpally"], 460),
    "Bengaluru - Hyderabad": (["Majestic", "Hebbal", "Marathahalli"], 880),
}
# Assumption: share of operator cancellations by hours of notice before departure. Reviews say "hours before".
NOTICE = [((0.5, 3), 0.35), ((3, 6), 0.25), ((6, 12), 0.15), ((12, 48), 0.25)]
# Assumption: today, without a rescue screen, share of stranded passengers who rebook on redBus within 2 hours.
REBOOK_TODAY = [(3, 0.08), (6, 0.12), (12, 0.16), (99, 0.28)]


def _notice(rng):
    r, acc = rng.random(), 0.0
    for (lo, hi), p in NOTICE:
        acc += p
        if r < acc:
            return round(rng.uniform(lo, hi), 1)
    return round(rng.uniform(12, 48), 1)


def generate() -> Path:
    rng = random.Random(SEED)
    DATA.mkdir(exist_ok=True)

    # 40 operators. Most cancel rarely, a few often, and three are getting worse in the last three weeks.
    ops = []
    for i in range(1, 41):
        kind = "rising" if i in (7, 19, 33) else "high" if i in (4, 12, 26, 38) else "normal"
        base = {"normal": rng.uniform(0.004, 0.015), "high": rng.uniform(0.03, 0.05), "rising": rng.uniform(0.008, 0.015)}[kind]
        primo = int(kind == "normal" and rng.random() < 0.25)
        rating = round(min(4.8, rng.uniform(3.6, 4.5) + 0.2 * primo - (0.3 if kind == "high" else 0)), 1)
        on_time = rng.randint(84, 95) if primo else rng.randint(62, 90)
        ops.append({"operator_id": i, "operator": f"Operator {i:02d}", "primo": primo, "rating": rating,
                    "on_time_pct": on_time, "_kind": kind, "_base": base})

    # Each route gets 10 operators; each runs 1-3 fixed daily services with a fixed boarding area and seat type.
    services = []
    names = list(ROUTES)
    for n, route in enumerate(names):
        areas, fare = ROUTES[route]
        for op in [ops[(n * 8 + k) % 40] for k in range(10)]:
            for _ in range(rng.choice([1, 2, 2, 3])):
                seat = rng.choice(["Sleeper", "Seater", "Sleeper"])
                t = rng.choice([rng.randint(19 * 60, 23 * 60 + 30), rng.randint(5 * 60, 8 * 60)]) // 15 * 15
                price = fare * (1.6 if seat == "Sleeper" else 1.0) * (1.1 if op["primo"] else 1.0) * rng.uniform(0.85, 1.2)
                services.append((route, op, rng.choice(areas), seat, t, int(round(price, -1)) - 1))

    trips, bookings = [], []
    for d in range(DAYS):
        day = START + timedelta(days=d)
        weekend = day.weekday() in (4, 5, 6)
        for route, op, area, seat, t, price in services:
            dep = datetime.combine(day, datetime.min.time()) + timedelta(minutes=t)
            total = 36 if seat == "Sleeper" else 40
            sold = min(total, int(total * rng.uniform(0.55, 0.9) + (6 if weekend else 0)))
            rate = op["_base"] * (5 if op["_kind"] == "rising" and d >= DAYS - 21 else 1)
            cancelled = rng.random() < rate
            notice = _notice(rng) if cancelled else ""
            fare = int(price * (1.08 if weekend else 1.0))
            tid = len(trips) + 1
            trips.append([tid, route, op["operator_id"], day.isoformat(), dep.strftime("%Y-%m-%d %H:%M"), area, seat,
                          fare, total, sold, total - sold, int(cancelled), notice])
            if cancelled:
                p = next(p for h, p in REBOOK_TODAY if notice <= h)
                for _ in range(sold):
                    bookings.append([len(bookings) + 1, tid, seat, fare, notice, int(rng.random() < p)])

    def write(name, header, rows):
        with (DATA / name).open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write("operators.csv", ["operator_id", "operator", "primo", "rating", "on_time_pct"],
          [[o["operator_id"], o["operator"], o["primo"], o["rating"], o["on_time_pct"]] for o in ops])
    write("trips.csv", ["trip_id", "route", "operator_id", "service_date", "departure", "boarding_area", "seat_type",
                        "fare", "seats_total", "seats_sold", "seats_left", "operator_cancelled", "cancel_notice_hours"], trips)
    write("cancelled_bookings.csv", ["booking_id", "trip_id", "seat_type", "fare_paid", "notice_hours",
                                     "rebooked_2h_today"], bookings)
    return DATA / "trips.csv"


if __name__ == "__main__":
    generate()
    print("wrote data/operators.csv, data/trips.csv, data/cancelled_bookings.csv")
