# Application security testing portfolio

An ethical-hacker portfolio in seven short documents. It shows the vulnerability lifecycle (scope, find, triage, report, fix, retest, keep a regression test) on systems the author owns: a self-built web application used as a security test sandbox, a web testing workbench, and a home-lab server.

Built with AI coding tools under the author's direction, checked by the author.

Open `index.html` in a browser for the home page. It works offline: it has no script and makes no external request, and it loads its fonts from `fonts/`. The documents are PDFs sized for US Letter.

| File | What it is | Pages |
|---|---|---|
| `01-READ-ME-FIRST.pdf` | The case in short, the honest limits, the file list and two reading paths. | 2 |
| `02-LIFECYCLE.pdf` | The lifecycle in depth, mapped to the SDLC and to common application security work. | 3 |
| `03-OWASP-TOP-10.pdf` | Each OWASP Top 10 (2021) item: what it is, its impact, its fix, and where the author's own testing has touched it. | 2 |
| `04-WEB-APPLICATION.pdf` | Security testing on the web application: the review method, the named security claims with the tests designed to keep them, and the security controls by OWASP class. | 4 |
| `05-WEB-TESTING-WORKBENCH.pdf` | Security testing in the workbench: the coverage radar's security checks, an output safety kit, and mutation testing as proof. | 3 |
| `06-FAULT-DETECTION.pdf` | Home-lab server fault detection: site findings and the server's own fault detection as one find-report-resolve flow. | 3 |
| `07-BEYOND-THE-BASELINE.pdf` | Where the evidenced work goes past a typical application security testing brief. | 1 |

The code samples are in the other folders of this repository.

## What is not here

- The systems themselves. The web application, the workbench and the server tools are not published; these documents describe them.
- Security report detail. The web application's full security report stays private. These documents give the method, the named claims and the security controls by OWASP class, with no finding counts, routes, reproduction steps or per-claim proof status.
- Anything from an employer, customer, client or third-party system. The workbench's early versions made passive, single-page visits to two public demo pages; no third-party weakness is shown.
- Scanner experience. The author has not used SAST, DAST or SCA scanner tools yet. The documents say so and treat them as a learning plan.

## How the PDFs were made

Each document was written as an accessible HTML page and printed to PDF with headless Chromium, offline. For print, the pages use static Noto Serif and Lato so the PDF text layer keeps its word spaces, and IBM Plex Mono for labels. The PDFs are tagged and carry a document outline built from their headings.

## Fonts

`fonts/` holds the Newsreader, Public Sans and IBM Plex Mono web fonts used by `index.html`. Each is licensed under the SIL Open Font License, Version 1.1, and its full license text is in `fonts/licenses/`. The PDFs embed subsets of IBM Plex Mono, Noto Serif and Lato, which are also licensed under the SIL Open Font License 1.1.
