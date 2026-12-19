-- Every query starts with "-- name: <query_name>". helpers.py runs them by name.
-- Postgres (Neon). Tables: operators, trips, cancelled_bookings (synthetic, see generate_dataset.py).

-- name: cancellations_by_route
-- How often the operator cancels, and how many passengers that strands, per route.
SELECT route,
       COUNT(*) AS departures,
       SUM(operator_cancelled) AS cancelled,
       ROUND(100.0 * SUM(operator_cancelled) / COUNT(*), 2) AS cancel_pct,
       SUM(CASE WHEN operator_cancelled = 1 THEN seats_sold ELSE 0 END) AS stranded
FROM trips
GROUP BY route
ORDER BY cancel_pct DESC;

-- name: cancellations_by_notice
-- How late the cancellation lands, and how many stranded passengers rebook on redBus within 2 hours today.
SELECT CASE WHEN notice_hours <= 3 THEN '0-3 h' WHEN notice_hours <= 6 THEN '3-6 h'
            WHEN notice_hours <= 12 THEN '6-12 h' ELSE 'over 12 h' END AS notice,
       COUNT(DISTINCT trip_id) AS cancelled_trips,
       COUNT(*) AS stranded,
       ROUND(100.0 * AVG(rebooked_2h_today), 1) AS rebooked_2h_pct
FROM cancelled_bookings
GROUP BY 1
ORDER BY MIN(notice_hours);

-- name: operator_scorecard
-- Cancellation rate per operator: earlier weeks vs the last 21 days. Rising = recent rate 2x+ earlier and >= 3%.
WITH cut AS (SELECT MAX(service_date::date) - 20 AS d FROM trips),
rates AS (
  SELECT t.operator_id, COUNT(*) AS trips, SUM(t.operator_cancelled) AS cancelled,
         COALESCE(AVG(t.operator_cancelled) FILTER (WHERE t.service_date::date < cut.d), 0) AS rate_before,
         COALESCE(AVG(t.operator_cancelled) FILTER (WHERE t.service_date::date >= cut.d), 0) AS rate_recent
  FROM trips t CROSS JOIN cut
  GROUP BY t.operator_id
)
SELECT o.operator, o.primo, o.rating, o.on_time_pct, r.trips, r.cancelled,
       ROUND(100.0 * r.cancelled / r.trips, 2) AS cancel_pct,
       ROUND(100 * r.rate_before, 2) AS before_pct, ROUND(100 * r.rate_recent, 2) AS recent_pct,
       (r.rate_recent >= 0.03 AND r.rate_recent >= 2 * r.rate_before) AS rising,
       RANK() OVER (ORDER BY r.rate_recent DESC) AS recent_rank
FROM rates r JOIN operators o USING (operator_id)
WHERE r.cancelled > 0
ORDER BY recent_rank, o.operator;

-- name: weekly_cancellations
-- Cancelled departures per route per week, and the change from the week before (LAG).
WITH w AS (
  SELECT route, DATE_TRUNC('week', service_date::date)::date AS week, SUM(operator_cancelled) AS cancelled,
         COUNT(*) AS departures
  FROM trips
  GROUP BY route, 2
)
SELECT route, week, departures, cancelled,
       cancelled - LAG(cancelled) OVER (PARTITION BY route ORDER BY week) AS change_vs_last_week,
       SUM(cancelled) OVER (PARTITION BY route ORDER BY week) AS running_cancelled
FROM w
ORDER BY route, week;

-- name: rescue_eligibility
-- For each cancelled trip: buses on the same route and night, from another operator, not cancelled, with seats,
-- leaving 1 h before to 4 h after it and at least 30 minutes after the passenger hears. Same rule as rescue.py.
WITH c AS (
  SELECT trip_id, route, operator_id, service_date, departure::timestamp AS dep, cancel_notice_hours AS notice_h,
         seats_sold AS passengers,
         departure::timestamp - cancel_notice_hours * INTERVAL '1 hour' AS heard
  FROM trips WHERE operator_cancelled = 1
),
alts AS (
  SELECT c.trip_id, COUNT(a.trip_id) AS n_alts, COALESCE(SUM(a.seats_left), 0) AS seats_alts
  FROM c LEFT JOIN trips a
    ON a.route = c.route AND a.service_date = c.service_date AND a.trip_id <> c.trip_id
   AND a.operator_cancelled = 0 AND a.seats_left > 0 AND a.operator_id <> c.operator_id
   AND a.departure::timestamp BETWEEN c.dep - INTERVAL '1 hour' AND c.dep + INTERVAL '4 hours'
   AND a.departure::timestamp >= c.heard + INTERVAL '30 minutes'
  GROUP BY c.trip_id
)
SELECT c.trip_id, c.route, c.notice_h, c.passengers, alts.n_alts, alts.seats_alts,
       (c.notice_h <= 12 AND alts.n_alts >= 3) AS eligible
FROM c JOIN alts USING (trip_id)
ORDER BY c.trip_id;

-- name: rebooked_today_eligible
-- Today's baseline for the headline: rebooked on redBus within 2 h, eligible late cancellations vs the rest.
WITH alts AS (
  SELECT c.trip_id, c.cancel_notice_hours AS notice_h, COUNT(a.trip_id) AS n_alts
  FROM trips c LEFT JOIN trips a
    ON a.route = c.route AND a.service_date = c.service_date AND a.trip_id <> c.trip_id
   AND a.operator_cancelled = 0 AND a.seats_left > 0 AND a.operator_id <> c.operator_id
   AND a.departure::timestamp BETWEEN c.departure::timestamp - INTERVAL '1 hour' AND c.departure::timestamp + INTERVAL '4 hours'
   AND a.departure::timestamp >= c.departure::timestamp - c.cancel_notice_hours * INTERVAL '1 hour' + INTERVAL '30 minutes'
  WHERE c.operator_cancelled = 1
  GROUP BY c.trip_id, c.cancel_notice_hours
)
SELECT CASE WHEN alts.notice_h <= 12 AND alts.n_alts >= 3 THEN 'eligible' ELSE 'not eligible' END AS segment,
       COUNT(*) AS stranded,
       SUM(b.rebooked_2h_today) AS rebooked_2h,
       ROUND(100.0 * AVG(b.rebooked_2h_today), 1) AS rebooked_2h_pct
FROM cancelled_bookings b JOIN alts USING (trip_id)
GROUP BY 1
ORDER BY 1;
