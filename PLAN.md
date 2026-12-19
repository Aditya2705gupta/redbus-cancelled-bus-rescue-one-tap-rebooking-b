# Plan: cancelled bus rescue

## Who uses it
- **Passenger** whose bus the operator cancels a few hours before departure. They see one rescue screen.
- **Post-booking product team at redBus** (owns changes, cancellations, refunds, reminders; RESEARCH.md, LinkedIn
  job). They use the team view to set the rule (notice window, minimum alternatives) and size it.
- Support and CLM care about the outcome: fewer calls, fewer lost repeat customers.

## The one question
When an operator cancels late, how many stranded passengers could redBus keep by offering 3 ranked alternatives
on one screen, and which operators and routes cause the cancellations?

## Data model (synthetic, fixed seed, 5 busy routes, 8 weeks)
- `operators.csv`: operator_id, operator (label like "Operator 07"), primo, rating, on_time_pct.
- `trips.csv`: one bus departure. trip_id, route, operator_id, service_date, departure (timestamp),
  boarding_area, seat_type, fare, seats_total, seats_sold, seats_left, operator_cancelled (0/1),
  cancel_notice_hours (blank when not cancelled).
- `cancelled_bookings.csv`: one row per passenger booking on a cancelled trip. booking_id, trip_id, seat_type,
  fare_paid, notice_hours, rebooked_2h_today (0/1: rebooked on redBus within 2 hours, today's flow).
- Shaped to public facts where they exist (fares near the ₹349 seen in the teardown, Primo, ratings); rates are
  my assumptions and labelled as such.

## Analysis
- **SQL** (`sql/queries.sql`): cancellation rate by operator with week-over-week trend (LAG) and a "rising" flag;
  by route; by notice window; rescue eligibility (cancelled ≤12 h before departure, ≥3 alternatives on the same
  route and night with seats); rebooked within 2 h today, by notice window.
- **Python** (`rescue.py`): the ranking. For a cancelled trip, candidates are same route, same service date,
  departing from 1 h before to 4 h after the original, not cancelled, seats left, not the same operator. Score:
  same boarding area, same seat type, on-time %, departure gap, price difference, rising-cancellation penalty.
  Top 3 shown. Then sizing: eligible share, rebook within 2 h today vs with rescue (assumed take-up),
  scaled to 141.5 M tickets (FY26). A/B sample size.
- No ML. A transparent score is enough for v1 and easy for ops to audit.

## Prototype screen
Phone mock in redBus style. "Today's app" shows the cancellation SMS-style alert and a login wall on Help.
"With rescue" shows what happened, refund amount and timeline, and 3 ranked buses; tap one to see the refund
applied against the new fare and the balance, then book. A picker switches between 5 sample cancellations (one
per route). Team view: rule controls (notice window, minimum alternatives, take-up) recompute the sizing, plus
an operator scorecard with rising flags and the "Check the numbers" links.

## Three test scenarios (unlike the main data)
1. A cancelled trip with no other bus that night → no alternatives, not eligible, rescue falls back to refund only.
2. A cancelled trip with 5 alternatives where the best match (same boarding area and seat type) is pricier than a
   worse one → ranking puts the same-area bus first, and the price difference is shown correctly.
3. Alternatives only from an operator with a rising cancellation rate and one sold-out bus → sold-out is
   excluded, the risky operator is still offered but carries the warning flag and ranks below an equal safe bus.

## Headline number
Rebooked on redBus within 2 hours, among passengers on eligible late cancellations: today vs with rescue, from
the sample, plus tickets kept a year at redBus scale. Filled in from `rescue.py` output.
