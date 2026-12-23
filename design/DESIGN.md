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

Restyled on 24 Dec 2026 to the Hub design master (`figma-bridge/master`, the Figma file pages "00 Foundations",
"01 Components" and "02 Templates"). The master is built on the core tokens of Astryx, Meta's design system.
The earlier timetable direction B, from 21 Dec, is still in git history.

- **Theme:** light by default. Dark is still there behind the theme switch, and the choice is remembered.
- **Stage band:** one dark band (`#0a1317`) at the top of the page, the only dark surface in light mode. It holds
  the headline, the main number (39.8% rebooked within 2 hours) and the flowchart, which sits in a white card.
- **Type:** Figtree, at 12, 14, 17, 20, 24, 29 and 42 px (Astryx's 14 × 1.2 scale). Labels are in sentence
  case, not uppercase.
- **Colour:** the page `#f1f4f7`, surfaces white, text `#0a1317` and `#445564`. The accent is redBus red
  `#d63b45`, and `#ff8a93` on the stage. Status colours are Astryx's success, warning and error.
- **Depth:** set by stacking, as Astryx does it. Flat cards get a border, raised content gets the low or medium
  shadow, the phone gets a device shadow.
- **Radius and controls:** radii are 8, 12 and 16 px; buttons are 36 px tall.
- **Phone:** always light, like the real app, and unchanged from before.
- **Layout:** no element overlaps another. The customer view puts the phone first, and the team view keeps the
  sidebar and the table.
- **Charts:** grey is today, green is what the rescue adds, the track is not rebooked. Labels sit on the bars.
- **Motion:** one gentle pulse on the next action, and none with reduced motion.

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
