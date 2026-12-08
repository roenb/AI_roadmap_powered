# TORK x DeploySmart x SmartTasks: three designs (brand1)

Adds three selectable designs next to deploysmart, jv and st. Nothing existing changes.

| id | name | idea |
|----|------|------|
| `ta` | A Handover | SmartTasks light workspace; TORK bronze as the action colour; TORK logo lockup in the header |
| `tb` | B Door and workspace | onyx TORK header and front door that hand over to the light SmartTasks workspace; Montserrat headings |
| `tc` | C TORK-led dark | onyx and bronze throughout; SmartTasks coral and blue as signal colours |

## Choosing one
* Preview on any device: add `?theme=tb` to the address (`?theme=server` goes back).
* For everyone, live: admin console > Design, or `DS_THEME=tb` in the environment. The partner name becomes **TORK** (override with `DS_PARTNER_BRAND`).
* The PDF report and the e-mails follow the chosen design (A and B: light pages, B has an onyx header band and cover in light; C: onyx cover). The TORK icon is on the cover and in the page header of the PDF.

## What is included
`engine/static/themes-tork.css` (the three designs; ta and tb reuse the proven SmartTasks light rules, so form fields, chips and selects are covered), `engine/static/brand/*` (TORK icon and wordmark, cut from the supplied logo), `engine/static/fonts/Montserrat-latin.ttf` (Latin subset of Montserrat, SIL OFL, licence file included). Patches: `config.py`, `app.py`, `static/index.html`, `static/app.js`, `mailer.py`, `report.py` and two assertions in `tests/test_design.py`.

## Colours
Bronze #CB7443, Deep Onyx #141A1E, white (from the TORK brand guide). Bronze on white is only 3.4:1, so light designs use #A5562A (5.3:1) for buttons and text. Text pairs are checked in `engine/tests/test_tork_themes.py`.

## Open points
* Neuropolitical (TORK's primary font) is not included, so headings use Montserrat. Send the font file (check its licence) to add it.
* The logo was supplied as a flat image on dark; the transparent versions are derived from it. A vector logo would be sharper.
* Arabic, Chinese and Vietnamese headings fall back to the system font (Montserrat has no such glyphs).
* Only Latin glyphs are in the subset (Western European languages, English and German included).
