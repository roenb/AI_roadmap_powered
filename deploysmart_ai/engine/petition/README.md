# Petition machine

People choose the company behind their router, switch, server, office device, car or hosting, check what matters to them, and get a request for AI controls: coverage, measurement, containment. They sign it, or send it themselves. If they like, they suggest existing solutions, IAIso among them.

| Page | What it does |
|---|---|
| `/petition` | The three-step wizard, English and German, with the comparison table. `?maker=fritz` opens with a maker chosen |
| `/` | A section and a menu link on the DeploySmart homepage (can be switched off) |
| `/admin` | Petition panel: settings, makers, suggestions, sending, delivery packs |

## Before you open signing
Signing starts **closed**. People can already write, copy and download a request.
1. Set up email sending (`DS_SMTP_*` in `engine/.env`) and `DS_PUBLIC_URL`. Without both, confirmation links can't work.
2. Have a lawyer check the consent text, the privacy notice and the process.
3. In `/admin`, enter the responsible operator, the privacy notice URL and a contact email. Signing can't be opened without them.
4. Sign once yourself, confirm, and withdraw.

To use a separate domain, point it at this server and set `DS_PETITION_HOSTS=example.org,www.example.org`. `DS_PUBLIC_URL` decides which domain the email links use.

## How a signature works
Form → confirmation email → a click on the page → it counts. Opening the link alone doesn't confirm, so mail scanners can't sign for someone. One address counts once per maker. The second email holds a withdrawal link that deletes everything.

**Stored:** name, place, country, answers, note and consent. The email address is deleted on confirmation unless the person wants updates; a keyed hash remains so nobody counts twice. No IP address or browser data. Unconfirmed signatures are deleted after 7 days. The existing "erase a person" function in `/admin` covers the petition too.
**Shown:** counts appear from 25 signatures per maker (adjustable).

## Delivering to a maker
1. Find the maker's official contact page. Enter the contact and that page in `/admin`, and save it as verified. No contacts are supplied, because guessed addresses would be wrong or spam.
2. A maker is due at **100** confirmed signatures, and again after each further 100. Change this under "Send from this many signatures".
3. Click **Send now**. The service emails the PDF to the verified contact, with your contact email as the reply address.

**Automatic sending** is a separate switch and starts off. With it on, the service sends as soon as a maker is due. It writes only to a verified email address, once per step. If sending fails, the maker stays due and the panel shows the reason.

For makers that only have a web form, download the **delivery pack** (PDF, list of people who agreed to share their name, a cover email draft and a manifest with checksums), deliver it, and click "Delivered by hand".

The email itself holds no names. They are in the PDF, and only for people who agreed.

## Suggested solutions and the comparison
`content/solutions.json` holds both. Nothing is ticked in advance, the list is alphabetical, and a maker isn't pointed to its own product. Only letters from people who tick IAIso mention it, and those also state its preview status.

Each row has a source and the file has a check date. Check the rows again before a launch and at least every quarter. A test fails if a solution has "yes" everywhere, because the headline would then be wrong.

## The optional AI helper
Off by default. When switched on, step 2 offers to suggest points from a description. Nothing downloads until the visitor allows it. The model (164 KB, ONNX) runs in the browser with onnxruntime-web (15 MB, served from this site), and the text isn't sent anywhere. It can only tick boxes, and visitors can untick them.

On 48 sentences it hadn't seen, it scored F1 0.66 against 0.56 for keyword matching. Its first suggestion was right 66% of the time. The training and test sentences were both written by Claude, so expect different results from real visitors. Retrain with `python engine/petition/model/train.py`; the server refuses a model that doesn't beat keywords.

## Changing content
- Letters, questions and interface: `content/content.json`. Raise `version` when you change what people sign.
- Countries: `content/countries.json`.
- Wording by kind of company: `for` and `not`/`only` in `content/content.json`. Hosting customers see "my sites" and "my account", not "my devices".
- Search words such as "switch" or "hosting": `words` under `categories`. The suggestions on the first page: `segments`.
- Companies: `content/oems.src.txt`, then `python engine/petition/build_oems.py --check`. The plane column comes from the Device Governance spec; blank means not assessed.
- Preview without a server: `PYTHONPATH=. python engine/petition/build_demo.py preview.html`

Keep every claim in the letters in line with the public repository. A test fails if a letter names IAIso without being asked to, or leaves out the preview status or the "no router port yet" sentence. Change both once a port exists.

## Tests
    python -m pytest engine/tests/test_petition.py -q
    python engine/tests/browser/run_petition_ui.py shots/      # Chrome, Playwright, onnx: four personas, keyboard, autofill, AI helper, admin, sending
