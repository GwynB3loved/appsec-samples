# Passive scanner excerpts

The check logic for five passive web-security checks: TLS certificate health, JavaScript library versions with known vulnerabilities, HTTP security headers, cookie flags, and cookies set before consent. The excerpts come from a candidate build, not yet merged, of LumenPort, a website-assessment tool the author is building.

These files are illustrations, not a runnable package. Each one keeps the functions that decide a verdict. The imports, the shared input-validation helpers (`S` in the code) and the code that turns verdicts into report rows are not included. A comment in the code marks each omitted block.

Built with AI coding tools under the author's direction, checked by the author.

## What a passive scanner checks, and why

A passive scanner judges only what an ordinary page visit already returns: the TLS handshake, the response headers, the cookies the site sets and the page markup. It sends no attack payloads, no extra requests and no login attempts. This makes it low-risk to run early and often against a site you are authorized to assess. It finds the configuration weaknesses that make other attacks easier: weak transport security, missing framing and content-sniffing protection, cookies that leak, libraries with published CVEs, and tracking that starts before consent.

The five excerpts follow the same design rules:

- **Codes in, codes out.** Before any check runs, the capture step changes raw values to fixed codes. Header values become flags and enumerations. Cookie names become keyed digests. Certificate facts become day counts and classes. The checks never see cookie values or header text. Their output holds only rule ids, counts and severities.
- **"Cannot tell" is never a pass.** When the data that a rule needs is missing, unreadable or incomplete, the rule reports `not_run` with a reason, for example `facet_missing` or `needs_manual_review`. It does not report `pass`.
- **Sources named where a standard applies.** In the TLS, header and cookie-flag checks, the comments name the RFC, the WHATWG or W3C section, or the CA/Browser Forum requirement that each rule comes from, and say where a rule goes past the standard (for example, the one-year HSTS floor follows the preload list, because RFC 6797 sets no minimum). The library rule follows the retire.js feed format and semantic versioning. The cookies-before-consent rule is product policy, not a requirement of a standard.
- **Graded severity.** A failure has a severity from S1 (highest) to S4, or `info`. When a rule finds more than one kind of failure, the most severe kind sets the result, and the count of failing items is kept.
- **Strict inputs.** Each check validates the input fields it reads (types, enumerations and number ranges) and refuses a bad value rather than guess. The TLS and cookie-flag checks also require the exact set of permitted keys; the cookies-before-consent check reads only the name class and the lifetime and ignores other keys.

## The excerpts

### TLS certificate: `excerpts/tls_certificate.py`

Judges the certificate that the crawl's own HTTPS connection received. It makes no extra connection. The check fails (S1) when the certificate has expired, is not valid yet or does not match the host name. It also fails (S1) when the chain does not end at a trusted public root, which includes self-signed and private-CA chains. A certificate that expires in fewer than 14 days fails at S3. With 14 to 29 days left, the check passes with an expiry advisory. An RSA key shorter than 2048 bits, an EC key shorter than 256 bits or a SHA-1 signature fails at S4. When the handshake failed for a TLS reason, that reason is the verdict. A plain-HTTP page gets `not_applicable`. When a fact that a rule needs is missing, the result is `not_run`, never `pass`. The rules come from RFC 5280 and the CA/Browser Forum Baseline Requirements.

### Library versions with known vulnerabilities: `excerpts/library_versions.py`

Identifies 73 common JavaScript and CSS libraries (for example jquery, bootstrap, lodash and angularjs) and their versions from the script and stylesheet addresses. Then it matches each name and version against a vulnerability feed in the retire.js `jsrepository.json` format. The check uses the feed only when the feed's sha256 matches a reviewed pin, so a feed that is not reviewed, or that was changed, cannot change the results. Without a pinned feed, the check reports `not_run`, never `pass`. No feed is pinned in this build (`FEED_PINS` is empty as delivered), so the check reports `not_run` until a reviewed feed is pinned; the tool's own tests pin the fictional feed in the fixtures. The parser is strict: a file larger than 8 MiB, a duplicate JSON key, NaN or Infinity, or an unknown severity word anywhere in the file makes the whole feed unusable, and so does an incorrect CVE id or version bound in the entry for an allowlisted library. The version comparison handles real-world version strings. Numeric parts compare as numbers (1.9 is lower than 1.10), and missing parts count as zero (1.2 equals 1.2.0). A pre-release sorts before its release, as semantic versioning specifies. An `atOrAbove` bound includes its version and a `below` bound excludes it. A match reports the library, the number of advisories, the highest severity (critical is S1, low is S4) and the CVE ids. The free text and links in the feed never go into the results. The name and version come from the file address, so they are a fingerprint, not a verified identity.

### Security headers: `excerpts/security_headers.py`

**HSTS.** HSTS counts only when it arrives over HTTPS with a max-age greater than zero. RFC 6797 tells browsers to ignore HSTS that arrives over HTTP, and max-age=0 removes the policy. Missing HSTS fails at S3. A max-age shorter than one year fails at S4. A `preload` flag without the conditions of the preload list is reported as `info`.

**Baseline headers.** The baseline rules check these headers:

- `X-Content-Type-Options: nosniff`.
- Framing protection. When an enforced CSP has a `frame-ancestors` directive, that directive takes priority over `X-Frame-Options`. A wildcard or bare-scheme source fails at S3.
- A `Referrer-Policy` that sends full URLs to other sites (`unsafe-url`, `no-referrer-when-downgrade`).
- `Permissions-Policy`, `Cross-Origin-Opener-Policy` and `Cross-Origin-Resource-Policy`.
- CORS credentials together with `Access-Control-Allow-Origin: *` (S3), or with `null` (S2, because `null` admits sandboxed documents).
- Product versions shown in `Server` or `X-Powered-By`.

A header that was present but could not be read gets `needs_manual_review` when its value would decide the rule. It is never treated as missing. (One case can still pass: an unreadable `Access-Control-Allow-Origin` does not matter when the response sends no credentials header.) A missing `Referrer-Policy` header is not judged, because a meta tag can also set the policy and this version of the crawl does not capture meta tags. The same source file also has Content-Security-Policy checks, which are not included here.

### Cookie flags: `excerpts/cookie_flags.py`

Judges each cookie that the page load set, against RFC 6265bis:

- A cookie without `Secure`, or any cookie on an HTTP page, travels in clear text (S3).
- A session-like cookie without `HttpOnly` is readable by scripts (S3).
- `SameSite=None` without `Secure` fails at S3. A missing `SameSite` attribute leaves the browser default and fails at S4.
- A `__Host-` or `__Secure-` cookie that breaks its prefix rules fails at S3.
- A `Domain` attribute that names a parent domain shares the cookie with sibling hosts (S4).

Each rule reports the most severe failure kind and a failure count summed over its failure kinds, so one cookie that fails two kinds counts twice (for example, a `__Secure-` cookie without `Secure` on a parent domain). Cookie names arrive as keyed digests with a name class (session-like, consent-like or other). Cookie values never reach the check.

### Cookies before consent: `excerpts/cookies_before_consent.py`

Examines the cookies that the first page load set, before any click on a consent banner. The check ignores cookies with consent-related names and cookies that expire on arrival. A persistent cookie (any lifetime longer than the browser session) whose name is neither consent-like nor session-like fails at S3. The check also gives each cookie a rule id from its name class and its lifetime bucket: session, shorter than 30 days, shorter than one year, or one year or more. A report can then count, for example, `other_year_plus` cookies. The output states the limit of the check's claim: a pass means only that the first load set no persistent, unclassified cookie.

## Fixtures

`tests/fixtures/scout/<check>/clean` and `.../defects` hold synthetic page records that show the input each check reads. The `clean` records are expected to pass. In the `defects` records, each listed case is expected to fail. The tests that load these fixtures are not included.

| Check | Excerpt | Cases |
|---|---|---|
| `tls.certificate` | `tls_certificate.py` | clean: public chain, 200 days left, RSA 2048, SHA-256. defects: expired certificate, and a fetch that failed with TLS reason `expired`. |
| `sec.library_versions` | `library_versions.py` | A fictional `examplelib` and a two-advisory feed (`feed-examplelib.json`). clean: 1.10.0 at the excluded bound, 2.0.0 above a pre-release bound, an unknown file, jquery without a version. defects: 1.2.0 at the included bound, 1.9 inside [1.2.0, 1.10.0). |
| `sec.hsts` | `security_headers.py` | clean: two years with preload, one year without preload. defects: max-age 300, HSTS on HTTP, no HSTS, preload without includeSubDomains, max-age 0. |
| `sec.headers_baseline` | `security_headers.py` | clean: the full baseline, frame-ancestors without X-Frame-Options. defects: a weak header set, ACAO `*` with credentials, a wildcard frame-ancestors that overrides X-Frame-Options, ACAO `null` with credentials, `no-referrer-when-downgrade`, a version in X-Powered-By only. |
| `cookie.flags` | `cookie_flags.py` | clean: correctly flagged cookies, no cookies. defects: SameSite=None without Secure, a `__Host-` cookie with a Domain, weak cookies, a `__Secure-` cookie on a parent domain. |
| `privacy.cookies_before_consent` | `cookies_before_consent.py` | clean: a consent cookie only, browser-session cookies only, no cookies. defects: an unclassified two-year cookie, an unclassified one-hour cookie. |

All data is fictional. The hosts are under `example.test`, and the advisory ids (`CVE-0000-0001` and similar) and feed links are not real. The 64-character hex values are digests of fictional data or repeated-digit placeholders such as `1111…` (by design, cookie names are always keyed digests). They are not keys.

## Provenance and edits

The excerpts were cut from a source archive with sha256 `3a5683213f51b10a…`. Each file header gives the origin path, the first 16 hex digits of the origin file's sha256 and the line ranges kept.

| Excerpt | Origin | Lines kept | Origin file sha256 | Reworded comment lines |
|---|---|---|---|---|
| `tls_certificate.py` | `tree/tools/scout/detectors/tls_cert.py` | 10-16, 35-100 | `5786a21e9493a54e…` | 87 |
| `library_versions.py` | `tree/tools/scout/detectors/components.py` | 40-63, 83-108, 134-192, 225-246 | `0bc9cb30bd500ba2…` | 43, 51 |
| `security_headers.py` | `tree/tools/scout/detectors/headers.py` | 45, 48-51, 100-103, 218-229, 286-392 | `db75986cec7ef87e…` | 48, 306, 346, 348 |
| `cookie_flags.py` | `tree/tools/scout/detectors/headers.py` | 46-47, 51, 204-229, 395-421 | `db75986cec7ef87e…` | none |
| `cookies_before_consent.py` | `tree/tools/scout/detectors/privacy.py` | 33-40, 58-63, 212-250, 273-284 | `762535c9ce81f4bb…` | none |

The code lines are verbatim. Seven comment lines were reworded to remove references to internal tracking items and job names. Their technical content did not change. In the fixtures, the `schema` labels lost a product-name prefix and the free-text `note` fields lost an internal job reference. Nothing else changed.
