# Requirements Analysis Questions

## Q1. [product owner] What happens when the user uploads a tax year that is already held?
Context: With at most two tax years kept at once, re-uploading a year already in the app needs a rule. The choice decides whether that year becomes the most recently uploaded one, which affects which year a later third upload evicts.

A. Replace that year's data with the new upload and treat the year as most recently uploaded (its place in the two-year window refreshes; a duplicate alone evicts nothing)
B. Replace that year's data but keep its original place in the upload order (a later new year can evict it sooner)
C. Keep the existing data and refuse the duplicate upload with a clear message
X. Other (please specify)

[Answer]:C

## Q2. [product owner] Does the Load Sample button stay, now that nothing loads automatically?
Context: Either way the app starts empty and nothing is seeded on startup. This choice only decides whether clicking Load Sample is an explicit user upload like any other, or whether samples are removed from the app entirely.

A. Keep the button: clicking it is an explicit upload and counts toward the two-year limit like any other upload; if the bundled files are absent it refuses with a clear message
B. Remove the button entirely: only files the user chooses through Upload PDF ever populate the app
X. Other (please specify)

[Answer]:B

## Q3. [developer] What counts as the browser session ending, so a refresh does not surprise the user?
Context: The server side is settled — a clean store on every backend start. The browser side still needs one rule, because a page refresh also fires unload events: the choice decides whether a simple refresh keeps the uploaded years or clears them.

A. Strictly ephemeral: wipe on backend start, on page unload/hide, and on new page load — a refresh clears everything too
B. Wipe on backend start and when the browser session truly ends (tab or window closed), but a refresh within the same tab session keeps the uploaded years
C. Wipe only on backend start and through an explicit end/reset action — no automatic browser trigger
X. Other (please specify)

[Answer]:B
