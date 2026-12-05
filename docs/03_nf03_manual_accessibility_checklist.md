# NF-03: Manual accessibility checklist (label, focus, contrast)

Fill the Result column yourself while using the app in Chrome. Add a screenshot to
`evidence/nonfunctional/` named `NF-03_<row>.png` for every Fail. Leave a cell empty until you have checked it.

Method: keyboard and mouse on `/login`, `/register`, `/workspaces`, and a task detail page, desktop viewport 1280x900.
Contrast values come from Chrome DevTools (inspect an element, click the colour swatch) or the axe result in NF-01.

| # | Check | Page | How to check | Result (Pass/Fail) | Notes / evidence file |
|---|-------|------|--------------|--------------------|-----------------------|
| 1 | Every input has a visible label | /login, /register | Look at each field; click the label text and confirm the input gets focus | Pass | Tester check in Chrome 158 |
| 2 | Inputs have an accessible name | /login | DevTools > Accessibility tab > select the input > Name is not empty | Pass | Chrome DevTools Issues panel lists 6 form fields without an id or name attribute (autofill hint, not a missing label). Screenshot: evidence/nonfunctional/NF-03_row2_issues_panel.png |
| 3 | Visible focus indicator on every interactive element | all four | Press Tab through the page; each stop must be visible | Pass | Tester check in Chrome 158 |
| 4 | Focus order follows reading order | all four | Tab through; order matches visual order | Pass | Tester check in Chrome 158 |
| 5 | Error text is visible and not colour-only | /login | Submit a wrong password; read the message | Pass | Message "Incorrect email or password." shown as red text below the password field. Screenshot: evidence/nonfunctional/NF-03_row5_error_text.png |
| 6 | Body text contrast at least 4.5:1 | all four | DevTools colour picker on body text and on the grey helper text | Pass | Tester check in Chrome 158 |
| 7 | Icon-only buttons have a name | task list | The delete button shows only a multiplication sign; check its accessible name | Pass | Tester check in Chrome 158 |
| 8 | Page has one h1 and a sensible heading order | all four | DevTools > Accessibility tree, or a heading-outline extension | Pass | Tester check in Chrome 158 |

Limitation to state in the report: this checklist covers one browser and no screen reader.
