# Prototype design notes

Redesign of `app/index.html` (21 Dec 2026), following the UI/UX brief: a prototype that reads as a real
product, not a demo page. The design system comes first, then the references it borrows patterns from.

## References (shortlist)

| Reference | What I looked at | Pattern taken |
|---|---|---|
| redBus Android app, our own phone walk-through (`report/screens/08, 17, 25, 48`) | Results list, cancellation policy sheet, checkout, My bookings | Cool-grey page with white cards. Departure time is the largest text on a bus card. Rating sits in a small green chip. One red pill action is pinned to the bottom. Policies are plain grid tables. |
| Page Flows: "Cancelling a booking" (Gojek, Hostelworld, Uber, OpenTable) | Booking status screens and cancel flows | Status first, in one line. One primary action, with other actions as quiet text buttons. Money shown as line items, not prose. |
| IBM Carbon: data table usage guidelines | Toolbar, sizing, expandable rows | Toolbar with search and filters above the table. Header rows and body rows share one height (40 px). Sortable column headers. Rows expand to show detail where it is needed. |
| shadcn/ui conventions | Tokens | Neutral greys plus one accent. 1 px borders instead of shadows. Small radius. |
| Tableau Public dashboards (general practice) | Chart choice | Each chart answers one question. Labels sit on the data rather than in a legend. |

I did not use Mobbin or Refero: both need an account. Nothing is copied from any of these. The page is an
original layout that uses redBus's colours and logo only inside the phone mock, with the "not affiliated"
footer.

## Design system

Two directions were built and compared side by side (A: neutral grey ops console; B: timetable). B was chosen
(21 Dec 2026); A is in git history (commit before "Make design B the page").

- **Direction:** a bus timetable. Ruled sections with a heavy top line instead of boxed cards, small uppercase
  labels, warm paper and ink rather than grey.
- **Type:** IBM Plex Sans for text, IBM Plex Mono for times and counts (like a departure board). Sizes 11, 12,
  13, 14, 16 and 18 px. One weight for headings (600).
- **Spacing:** 4 px grid (4, 8, 12, 16, 24, 40).
- **Radius:** 2 px for controls. The phone keeps the app's own 12 px cards and pill buttons.
- **Colour, page shell:** paper `#f5f2ec` and ink `#1c1b19` in light; near-black `#0f0f0e` in dark (default).
  One accent, redBus red (`#d63b45`), for the primary action and the active sort. Status colours: green for
  positive, amber for warning, red for negative.
- **Colour, phone:** always light, like the real app, whatever the page theme.
- **Flowchart:** two routes drawn as stops on a line. Failing stops are red, the new step is a filled ink stop,
  the outcome a filled green stop.
- **Layout:** customer view puts the phone first and the trip as a ticket stub beside it. Team view keeps the
  rule and its 4 numbers in a sticky sidebar, so they stay in sight while the trips table, the main column,
  changes underneath.
- **Charts:** grey = today, green = what the rescue adds, track = not rebooked. Labels are on the bars.
- **Motion:** one gentle pulse on the next action, and none at all with reduced motion.

## States covered

- **Loading:** skeleton rows while `rescue.json` loads.
- **Error:** if it fails, a message with a Retry button.
- **Empty:** search or filters with no match show a message and "Clear filters".
- **Success:** "You're booked".
- **In-progress:** a "Holding your seat" spinner.
- **Dead end today:** the OTP login wall.

## Final check against the references

- **Bus cards:** they read like the app's results list: time first, then operator, seats left and a rating chip.
- **Rebook sheet:** it follows the cancel-flow pattern of status, line items and one pill.
- **Team view:** it is an ops table, not a tile dashboard; the sidebar holds the rule, the table is the page. It has search, a route filter, sortable columns and
  expandable rows showing the 3 ranked buses per cancelled trip. Above it sits a compact rule bar, and one
  chart that answers "where does the rescue add rebookings".
