# Keep stranded passengers on redBus when the operator cancels late

An independent project on **redBus**, built with public information by Aditya Gupta, B.Tech, NSUT.
It is not affiliated with or endorsed by redBus.

**Live prototype:** https://redbus-cancelled-bus-rescue-one-tap.vercel.app  ·  **Deck:** [report/report.pdf](report/report.pdf)

> Synthetic data: 5,712 bus departures on 5 routes over 8 weeks, generated to a fixed seed and shaped to the
> phone walk-through and public review themes. Findings are illustrative, not redBus's real numbers.

## Problem

redBus sells the ticket, but the operator runs the bus. The worst reviews are about what happens after booking:
last-minute operator cancellations, buses not showing up, slow or disputed refunds, and being passed between
redBus and the operator ([Top5India](https://www.top5india.com/travel-sites/reviews/redbus/),
[Vouchmeter](https://www.vouchmeter.com/brand/redbus.in),
[App Store reviews](https://apps.apple.com/us/app/733712604?see-all=reviews&platform=iphone)).

At redBus's scale, 141.5 million tickets in FY26 and about 70% of India's online bus ticketing
([CapitalVia](https://www.capitalvia.com/explained/how-makemytrip-makes-money-explained/),
[IIDE](https://iide.co/case-studies/swot-analysis-of-redbus/)), even a small cancellation rate strands a lot of
people. Each one is a refund, a support call, and a passenger who may book on AbhiBus next time.

## The customer

A passenger with an overnight Delhi to Jaipur sleeper, standing at Anand Vihar with a bag at 19:50. The bus
leaves at 21:30.

1. An alert says the operator cancelled the bus and the refund has started.
2. They tap Help. The app asks for a mobile number and an OTP before anything else
   (`report/screens/27_help.png`).
3. Nothing offers another bus. Five other buses with seats leave from this route tonight, but finding them means
   a fresh search and a fresh payment, with the old fare still on its way back.
4. They leave, or book on another app.

> "Almost every time I book a bus through the app, it ends up getting cancelled at the last minute — sometimes
> just hours before departure."
> ([App Store review](https://apps.apple.com/us/app/733712604?see-all=reviews&platform=iphone))

The phone walk-through (`research/teardown.md`) found nothing in the booking flow about the operator
cancelling. The cancellation policy, the ₹50 Free Cancellation add-on and the date-change policy all assume the
passenger is the one cancelling. Reaching any support contact took 7 more taps after checkout, past two OTP walls.

## Findings

All from the synthetic sample (5,712 departures, 67 cancelled by the operator, 1,980 passengers stranded).

1. **1.19% of tickets end in an operator cancellation** (1,980 of 166,013 seats sold). Bengaluru to Chennai is the
   worst route at 1.55% of departures.
2. **67.8% of stranded passengers hear 12 hours or less before departure** (1,342 of 1,980), and they rebook on
   redBus least: 9.0% within 2 hours at 0 to 3 hours of notice, against 30.4% with more than 12 hours.
3. **62.2% of stranded passengers fit the first version's rule**: cancelled 12 hours or less before departure,
   with 3 or more other buses with seats that night (41 trips, 1,231 passengers). Today 11.0% of them rebook
   within 2 hours.
4. **With the rescue screen, that rises to 39.8%** if 40% of passengers shown 3 good buses book one, capped by the
   seats left on those buses. That is 354 more passengers kept in the sample, and about **3.0 lakh tickets a
   year** if the sample's rates held across 141.5 million tickets.
5. **3 operators have rising cancellations**: Operator 19 went from 0% to 7.1% of departures in the last 21 days,
   Operators 07 and 33 from 0% to 4.8%. The ranking pushes them down and badges them.

## Recommendations

1. **Replace the cancellation alert with the rescue screen for late cancellations.** Owner: the post-booking
   product team (changes, cancellations, refunds). Expected impact: 2-hour rebooking on eligible cancellations
   from 11.0% towards 39.8% in this sample. Test: A/B randomised by cancelled trip, 735 passengers (about 25
   trips) per arm, at least 2 weeks.
2. **Apply the refund to the new fare in the same tap.** Owner: post-booking with payments. The passenger sees
   "New fare, minus refund, you pay" before confirming. Test: part of the same A/B; watch refund complaints.
3. **Track operator cancellation rate as a weekly scorecard with a rising flag.** Owner: supply and operator
   teams, using the `operator_scorecard` query. Expected impact: fewer rescues onto buses that also cancel. Test:
   the second-cancellation guardrail in the A/B.

## Product thinking

- **Why this first:** cancellations are the loudest complaint theme, and the fix reuses inventory redBus already
  lists. No new supply, no operator change, one screen.
- **Success metric:** share of passengers on eligible cancellations who rebook on redBus within 2 hours.
- **Guardrails:** rescued passengers whose new bus is also cancelled; refund complaints and support contacts per
  cancellation.
- **Smallest version worth shipping:** only cancellations 12 hours or less before departure, only when 3 or more
  buses with seats leave the same night. No seat hold, no ML ranking.
- **Trade-off:** a slightly worse bus shown fast beats a perfect bus after the passenger has left the app. So the
  ranking favours buses the passenger can actually reach from the same boarding area, over the cheapest or the
  best-rated.
- **A/B plan:** randomise by cancelled trip (everyone on one bus sees the same version). Ship if 2-hour rebooking
  rises by 5 points or more and both guardrails hold. Read the 0 to 3 hours of notice group separately.
- **What to test next:** whether a short seat hold while the passenger decides lifts take-up when seats are scarce.

## SQL queries

| Query | Purpose | Rows |
|---|---|---|
| `cancellations_by_route` | Departures, operator cancellations, cancel % and stranded passengers per route | 5 |
| `cancellations_by_notice` | Cancelled trips, stranded passengers and today's 2-hour rebooking by hours of notice | 4 |
| `operator_scorecard` | Cancel rate per operator, earlier vs last 21 days, rising flag (`FILTER`, `RANK`) | 31 |
| `weekly_cancellations` | Cancellations per route per week, change vs last week and running total (`LAG`, running `SUM`) | 40 |
| `rescue_eligibility` | Alternatives and seats left per cancelled trip, and whether it fits the rule (self-join) | 67 |
| `rebooked_today_eligible` | Today's 2-hour rebooking for eligible vs other cancellations (the headline baseline) | 2 |

`rescue.py` ranks the alternatives and sizes the rule in pandas. A test checks that it counts the same
alternatives and seats as `rescue_eligibility` for every cancelled trip, and the same rising operators as
`operator_scorecard`.

## Walkthrough

1. Open the prototype. The flowchart at the top shows today's path and the fix. "Customer view" and "With
   rescue" are on. "Guide me" walks through the steps below.
2. The phone shows the Delhi to Jaipur 21:30 bus cancelled 1.7 hours before departure, the full refund of ₹841,
   and 3 buses: 21:00 from Anand Vihar (₹97 more), 21:30 from Anand Vihar (₹389 less), 23:15 from Kashmere Gate.
3. Tap the top bus. The sheet shows the new fare, the refund taken off and "You pay ₹97". Tap "Pay ₹97 and book":
   after "Holding your seat", you're booked.
4. Switch "App version" to "Today's app": the alert says the refund has started, and "Get help" leads to a login wall.
5. Pick another cancelled trip from the sample. Some alternatives are cheaper, so the sheet shows money back.
6. Flip the switch to "redBus team view". Change "Operator cancelled within" (6, 12, 24 hours, any), "Other buses
   with seats" (1, 2, 3, 5) and the take-up slider: the share who see the screen, both rebooking rates, the
   tickets a year and the chart by notice recompute. The operator table sorts by any column and flags the 3
   rising operators.
7. "Cancelled departures" lists all 67 cancelled trips. Search by route or operator, filter by route or to
   eligible trips only, sort any column, and open a row to see the 3 buses the rescue screen would rank.
   "Check the numbers" links each number to its SQL lines and CSV.

The design notes (references, design system, states) are in [design/DESIGN.md](design/DESIGN.md).

## Tested with

The three scenarios from PLAN.md, each a small hand-made dataset unlike the main data (`tests/test_project.py`):

| Scenario | Expected | Result |
|---|---|---|
| Cancelled trip with no other bus that night | no alternatives, not eligible, nothing counted as kept | passed |
| Same-area bus costs ₹150 more than a cheaper bus from another area; one bus leaves before the passenger can reach it | same-area bus ranked first, unreachable bus excluded, price differences +₹150 and −₹300 | passed |
| Identical buses from a rising and a safe operator, plus a sold-out bus | sold-out excluded, safe operator first, rising one flagged | passed |

Also tested: the data reproduces from the seed, every query returns rows on Neon, SQL and pandas agree, the
sizing is capped by seats and never drops below today, and the A/B formula gives the textbook 686 per arm for
10% to 15%.

## How I used AI and how I checked it

Claude (an AI assistant) drafted the data generator, the SQL, the ranking and sizing code, the prototype and the
deck from RESEARCH.md and the phone walk-through. I checked the ranking by hand on the Delhi to Jaipur sample,
made SQL and pandas agree through a test, and wrote three hand-made scenarios with known answers. One
correction: the first A/B size was 35 passengers per arm, because it was sized for the assumed 29-point lift.
That is far too small to trust, so I resized it for the smallest lift worth shipping (+5 points): 735 per arm.

## Decisions

- **Product track, synthetic data.** redBus's booking and cancellation data is not public. The departures,
  cancellations and rebookings are synthetic; fares sit near the ₹349 seat seen in the walk-through.
- **All rates are my assumptions** and live at the top of `generate_dataset.py` and `rescue.py`: cancellation
  rates, notice hours, today's rebooking rate by notice, and the 40% take-up.
- **A transparent score, not ML, for the ranking.** Same boarding area +3, same seat type +1.5, on-time %, minus
  departure gap, extra fare and a rising-cancellation penalty. Ops can read and change it; learning the weights
  from real picks is a next step.
- **Reachable buses only:** same night, 1 hour before to 4 hours after the cancelled bus, and at least 30 minutes
  after the passenger hears. Same-operator buses are left out.
- **Rising flag uses the whole 8 weeks** (a snapshot as of the last day), not the data available at each
  cancellation.
- **Operator names are placeholders** ("Operator 07"); routes and boarding areas are real place names only.
- **Tableau left out.** It belongs to the data track; the operator scorecard is in the team view and SQL instead.
- **Logo** checked against the Wikimedia file named in `app/logo-source.txt` and shown only in the phone mock.

## Limitations

- Synthetic data: the 11.0%, 39.8% and 3.0 lakh show the method, not redBus's numbers. The 3.0 lakh scales a
  1.19% stranded share that is itself an assumption.
- The 40% take-up is a guess. The A/B test is the only way to know it; the team view slider shows how much the
  result depends on it.
- Seats left on alternatives are static. When two cancellations on one night compete for the same bus, the
  sizing overcounts.
- Randomising the A/B by trip clusters passengers. The 735 per arm ignores that, so the real test needs more trips.
- The phone walk-through was logged out, so the post-booking cancellation alert in the prototype is my
  reconstruction, not a captured screen.

## Reproduce

Needs a Postgres connection string in `.env` as `DATABASE_URL` (a free Neon database works).

```bash
pip install -r requirements.txt
python generate_dataset.py      # writes data/*.csv (fixed seed)
python helpers.py               # loads the CSVs into Postgres and runs every query in sql/queries.sql
python rescue.py                # ranking, sizing and A/B size; writes app/rescue.json for the prototype
python -m pytest -q
```
