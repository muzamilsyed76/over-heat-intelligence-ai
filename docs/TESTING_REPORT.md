# Testing report (16 December 2026, Linux, Python 3.13, headless Chromium)

## Automated tests: 26 passed (`pytest`)
Upload validation, XLSX, analysis, models, notebook reproduction, feature separation, reports, alerts, maintenance, exports,
schema upgrade, rollback, backup/restore and rejection of bad files, persistence in a new process, busy port, host check.

## Browser checks on the running application: passed
- Exactly 8 primary navigation links on every page; each opens its content.
- Upload, preview, mapping, analysis, cleaned download; XLSX upload.
- Original model in the page shows 0.273 / 0.400 / 0.667 / 0.500 / 0.497.
- Profiles, history paging, comparison. Simulation start, pause, resume, stop, reset.
- Alert acknowledge, note, resolve. Maintenance create, overdue, complete, calendar.
- 7 report previews and PDF downloads. All AI Lab tabs. System health, backup button.
- Overview filters, clear, sidebar collapse, mobile menu. Six CSV exports.
- No horizontal page overflow at 360, 390, 430, 768, 1024, 1366, 1920 px (every page and tab). No console errors.

## Found and fixed during testing
- A simulated reading in flight could be left out of a saved run.
- Current sensor values disappeared on pause; one Overview KPI wrapped alone.
- PDF chart titles could be split from their charts; date labels were crowded.

## Not tested
Windows and the batch scripts, other browsers, real phones, screen readers, large (near 50,000 row) uploads in the browser,
drag and drop, and a security review.
