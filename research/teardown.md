# redBus Android app teardown

Walked on 19 Dec 2026, 14:43–14:48, on an Android phone (package `in.redbus.android`). The app opened at
first-run onboarding and was **not logged in**, so it was walked as a new, logged-out customer. Route: Delhi to
Jaipur, travel date Sun 20 Dec. No order was placed, nothing was typed except the city names, no permission was
granted, and the walk stopped at "Pay now".

The case study idea is rescuing passengers whose bus the operator cancels. So beyond the standard walk, I looked
for anything the app tells a passenger, before or after booking, about operator cancellations.

## Walk

| # | Step | Screen file | Taps | Seconds (est.) | What slowed or confused a customer here |
|---|---|---|---|---|---|
| 1 | Open app: country and language | 01_language.png | 1 | 3 | Fine. India and English are pre-selected, so one tap. |
| 2 | Login wall | 02_login_wall.png | 1 | 4 | A full-screen OTP login comes before any search. The "Skip" link is small, top right. |
| 3 | Location prompt | 03_location_prompt.png | 1 | 3 | Second interstitial in a row. Skip is again a small link. |
| 4 | Notification prompt over Home | 04_notif_prompt.png | 1 | 2 | Third interruption before the customer can search. |
| 5 | Home | 05_home.png | 0 | 3 | Clear: From, To, Today/Tomorrow chips, one red "Search buses" button. |
| 6 | Search: From | 06_search_from.png | 2 | 4 | Autocomplete lists the city plus its boarding points. Good. |
| 7 | Search: To | 07_search_to.png | 2 | 4 | The To field doesn't open by itself after From is picked, so it takes an extra tap. |
| 8 | Results list | 08_results.png | 2 | 5 | 258 buses. The first screen is mostly banners (NueGo, Primo, Free Cancellation, RSRTC, AI filter). Only one bus card is visible above the fold. |
| 9 | Seat map opened by mistake | 09_seat_layout.png | 1 | 2 | My Search tap landed on a bus card while the list loaded. The layout moved under my finger. |
| 10 | Results, scrolled | 10_results_scroll.png | 1 swipe | 4 | Cards show rating, comfort score and "On Time Guarantee". They show no cancellation policy and no sign of how often the operator cancels. A full-width Primo banner sits between cards. |
| 11 | Sort & Filter | 11_sort_filter.png | 1 | 3 | 13 filter groups. The AI box comes first. |
| 12 | Filter: Other Features | 12_filter_other.png | 1 | 3 | "On Time" matches only 10 of 258 buses. |
| 13 | Filter: Bus Features | 13_filter_features.png | 1 | 3 | Free Cancellation (199), High Rated (188), Live Tracking (182), Primo (60). There is no filter for operators that rarely cancel. |
| 14 | Bus page, first try | 14_seat_loading.png | 2 | 15+ | The seat screen and info sheet stayed blank for over 15 seconds. I had to back out and retry. |
| 15 | Seat map, retry | 15_seat_layout.png | 1 | 8 | Loaded on retry. Clear prices per seat, with women-only and sold seats marked. |
| 16 | Bus info sheet | 16_bus_info.png | 1 swipe | 4 | Exact photos, "New bus", "9.2/10 comfort", "Top 5%". Good trust signals. |
| 17 | Cancellation policy | 17_cancel_policy.png | 1 swipe | 15 | A 5-row table that still lists windows already in the past ("Before 13th Dec"), with no marker for the row that applies now. Five footnotes. Nothing covers the operator cancelling. |
| 18 | Date change policy | 18_date_change_policy.png | 1 swipe | 4 | Simple: date change is free until 19 Dec, 21:30. |
| 19 | Route and boarding points | 19_boarding_points.png | 1 swipe | 6 | Boarding runs from 04:30 to 05:40, but the card says the bus departs at 05:30. The policy says no cancellation after departure "from the first boarding point" (04:30). |
| 20 | Seat selected | 20_seat_selected.png | 2 | 3 | Clear: "1 seat selected ₹349", "Select boarding & dropping points". |
| 21 | Pick boarding point | 21_pick_boarding.png | 1 | 4 | Five points with times. Clear. |
| 22 | Pick dropping point | 22_pick_dropping.png | 1 | 3 | Auto-advanced from boarding. Good. |
| 23 | Passenger information | 23_checkout.png | 1 | 5 | Phone, email and state are asked again because the walk was logged out. Not filled in. |
| 24 | Checkout add-ons | 24_checkout_addons.png | 1 swipe | 8 | Free Cancellation costs ₹50 per passenger ("Bought by 1,19,417+ people in the last month"). It covers only the passenger cancelling up to 6 hours before departure. |
| 25 | Checkout bottom | 25_checkout_bottom.png | 1 swipe | 4 | Travel insurance (₹15, Acko), GST box, "Pay now ₹349". I stopped here and went Back. |
| 26 | Bookings tab | 26_bookings.png | 5 | 3 | "Login to manage your trips". Nothing works without OTP. |
| 27 | Help tab | 27_help.png | 1 | 3 | The Help tab goes straight to an OTP login wall. No FAQ, no "my bus was cancelled" entry. |
| 28 | Closing Help | 28_help_closed.png | 1 | 3 | Closing the login wall drops the customer on Home, not Help. A promo video pops up, and the date has reset to today. |
| 29 | My Account, More | 30_account_more.png | 2 | 4 | "Help" is the 6th row under "More", below Offers, Referrals, Trending videos, Know about redBus and Rate app. |
| 30 | Help sheet | 31_account_help.png | 2 | 6 | The first tap did nothing. The second opened a sheet: "Chat with us" plus three phone lines. "Chat with us" also led to the OTP wall (same screen as 27, not kept). |

About 30 screens, about 45 taps, about 2.5 minutes from first open to "Pay now". It took 7 more taps to find any way to
contact support.

## Friction points

1. **Nothing tells the passenger what happens if the operator cancels** (10_results_scroll.png,
   13_filter_features.png, 17_cancel_policy.png, 24_checkout_addons.png). The cancellation table, the ₹50 Free
   Cancellation add-on and the date-change policy all assume the passenger is the one cancelling. No card, filter
   or checkout block says how often this operator cancels, or what redBus will do if it does: refund timing,
   rebooking, a seat on another bus. Last-minute operator cancellation is the top complaint in RESEARCH.md ("it ends
   up getting cancelled at the last minute — sometimes just hours before departure", App Store reviews). Yet the
   booking flow is silent on it, so the passenger finds out only after the bus has gone.
2. **A stranded passenger hits login walls on the way to help** (26_bookings.png, 27_help.png, 28_help_closed.png,
   31_account_help.png). Bookings, the Help tab and "Chat with us" all need an OTP first. Closing the wall drops the
   customer on Home under a promo video. The only route that works without logging in is My Account > More > Help
   (the 6th row), and it gives phone numbers. Someone standing at a boarding point at 4:30 am with a cancelled bus
   needs one tap to "find me another bus", not a login and a menu hunt.
3. **The cancellation policy is hard to read at the moment it matters** (16_bus_info.png,
   17_cancel_policy.png). It is a 5-row table and 3 of its rows are already in the past on the day of booking.
   Nothing marks "you are here", and five footnotes follow. The add-on's "6 hours before departure" rule is not
   matched to a clock time, while the date-change policy right below it is ("Until 19 Dec, 21:30"), so the same
   sheet uses two styles.
4. **Departure time is ambiguous** (10_results_scroll.png, 19_boarding_points.png). The card says 05:30, but boarding
   starts at 04:30, and the cancellation cutoff is tied to "the first boarding point". A passenger boarding at
   Dhaula Kuan (05:30) can't easily tell when their window closes, or when a cancellation alert would have to reach
   them to be any use.
5. **The bus page stalled for 15+ seconds** (14_seat_loading.png). The first open of a bus showed a blank seat
   map and a blank info sheet until I backed out and retried. A slow day is fine when booking ahead. When rebooking
   after a cancellation, every blank screen costs a seat.

## What the app does well

- Search is fast: city autocomplete that includes boarding points, plus Today/Tomorrow chips, gets from Home to 258
  results in about 6 taps (05_home.png to 08_results.png).
- Strong pre-trip trust signals: exact photos, comfort score, "89% on time, based on live tracking", Primo's
  "on time or 50% cashback" and a clear seat map with prices and women-only seats (09_seat_layout.png,
  15_seat_layout.png, 16_bus_info.png).
- Add-ons are priced plainly with a clear yes/no choice (Free Cancellation ₹50, insurance ₹15), and date change is
  free with an exact deadline (18_date_change_policy.png, 24_checkout_addons.png).

## Privacy

The app was logged out for the whole walk, so no screen shows Aditya's name, phone, address, orders or payment
methods. Nothing was typed except "Delhi" and "Jaipur". The phone numbers on 31_account_help.png are redBus's public
support lines. The status bar shows only the clock, battery and app icons. Cropping it off needed a tool that
wasn't approved in this unattended run, and nothing in it is personal, so it was left in.

- Kept only in research/screens/ (not for the deck): 01–04 (onboarding prompts), 06, 07, 11, 12, 20–23, 28, 30.
  Of these, 23_checkout.png shows only empty contact fields, but it is a form screen, so it stays out.
- Copied to report/screens/ for the deck, each re-read to confirm nothing personal: 05_home, 08_results,
  10_results_scroll, 13_filter_features, 14_seat_loading, 16_bus_info, 17_cancel_policy, 18_date_change_policy,
  19_boarding_points, 24_checkout_addons, 25_checkout_bottom, 26_bookings, 27_help, 31_account_help.

## Logged in (added 19 Dec, after the walk)
Logged in with Aditya's number by OTP (the app read the SMS itself). The account has no trips in the last 6 months,
so My bookings (48_bookings_loggedin.png) and Help both say "No recent trips". A cancelled trip still can't be
seen in the app; the cancellation screen in the prototype is designed from RESEARCH.md and the cancellation policy
screen (17_cancel_policy.png). Login popped a "₹100 off your first train booking" promo, which was closed.
Copied to report/screens/: 48_bookings_loggedin (nothing personal on it).

Personal details removed: yes
