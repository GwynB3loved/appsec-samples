# Security header check: HSTS and the baseline response headers.
#
# Illustration only: an excerpt of a passive scanner's check logic, not runnable on its own.
# Origin: tree/tools/scout/detectors/headers.py
# Source archive sha256 3a5683213f51b10a...; origin file sha256 db75986cec7ef87e...
# Lines kept: 45, 48-51, 100-103, 218-229, 286-392, verbatim except comment lines 48, 306, 346, 348, reworded to drop internal references.
# Not included: the imports; `S`, the schema-validation helpers (SEVERITIES);
# and the module that turns verdicts into report rows. Omitted lines are marked below.

CANNOT_TELL = 'needs_manual_review'

# ... lines 46-47 omitted: cookie field names (see cookie_flags.py) ...

# Hsts_age floor: one year, as the HSTS preload list requires. RFC 6797
# sets no minimum (section 11.2 only weighs long against short max-age values).
HSTS_MIN_AGE = 31536000
HTTPS, HTTP = 'https', 'http'

# ... lines 52-99 omitted: CSP source-list helpers ...

def frame_ancestors_protect(policies):
    """CSP3 section 6.4.2 frame-ancestors; a wildcard or bare scheme allows any framer."""
    lists = [policy['frame-ancestors'] for policy in policies if 'frame-ancestors' in policy]
    return any(not source['wildcard'] and not set(source['schemes']) & {'http:', 'https:'} for source in lists)

# ... lines 104-217 omitted: CSP script-source rule and input validation ...

def verdict(check, rule, outcome, severity=None, count=0, reason=None, counts=None):
    return {'check_id': check + ':' + rule, 'rule_id': rule, 'verdict': outcome,
            'severity': severity if outcome == 'fail' else None,
            'count': count if outcome == 'fail' else 0, 'reason': reason,
            'actual': dict(counts or {})}


def worst(failures):
    """failures: [(severity, item count)]; returns (outcome, severity, count)."""
    if not failures:
        return 'pass', None, 0
    return 'fail', min((s for s, _ in failures), key=S.SEVERITIES.index), sum(n for _, n in failures)

# ... lines 230-285 omitted: Content-Security-Policy verdicts ...

def hsts_verdicts(codes, blind, scheme, counts):
    check = 'sec.hsts'
    if scheme is None:
        return [verdict(check, rule, 'not_run', reason='facet_missing', counts=counts)
                for rule in ('hsts_present', 'hsts_age', 'hsts_preload')]
    # Over https an unreadable STS header may or may not set a policy: cannot tell. Over http
    # section 8.1 below ignores any value, so the http verdict does not need it.
    if scheme == HTTPS and 'strict-transport-security' in blind:
        return [verdict(check, rule, 'not_run', reason=CANNOT_TELL, counts=counts)
                for rule in ('hsts_present', 'hsts_age', 'hsts_preload')]
    hsts = codes.get('strict-transport-security')
    # RFC 6797 section 8.1: a UA ignores STS received over non-secure transport (and
    # section 7.2 says a host must not send it there), so on http it is absent, not a pass.
    # Section 6.1.1: max-age is required, and max-age=0 removes the policy.
    effective = scheme == HTTPS and hsts is not None and hsts['max_age'] is not None and hsts['max_age'] > 0
    rows = [verdict(check, 'hsts_present', 'pass' if effective else 'fail', 'S3', 1, counts=counts)]
    if not effective:
        rows += [verdict(check, rule, 'not_applicable', reason='no_hsts_policy', counts=counts)
                 for rule in ('hsts_age', 'hsts_preload')]
        return rows
    # RFC 6797 section 6.1.1 max-age; the one-year bar is HSTS_MIN_AGE's (preload list).
    rows.append(verdict(check, 'hsts_age', 'pass' if hsts['max_age'] >= HSTS_MIN_AGE else 'fail', 'S4', 1, counts=counts))
    # preload is outside RFC 6797 (section 12.3 leaves pre-loading to UAs); the preload list
    # requires max-age >= one year and includeSubDomains (section 6.1.2), so an unmet
    # preload is advisory only: severity info.
    accidental = hsts['preload'] and (hsts['max_age'] < HSTS_MIN_AGE or not hsts['include_subdomains'])
    rows.append(verdict(check, 'hsts_preload', 'fail' if accidental else 'pass', 'info', 1, counts=counts))
    return rows


def baseline_verdicts(codes, blind, counts):
    check = 'sec.headers_baseline'
    rows = []

    def add(rule, ok, severity):
        rows.append(verdict(check, rule, 'pass' if ok else 'fail', severity, 1, counts=counts))

    def cannot_tell(rule):
        rows.append(verdict(check, rule, 'not_run', reason=CANNOT_TELL, counts=counts))

    # WHATWG Fetch 'X-Content-Type-Options header': only the nosniff token counts.
    if 'x-content-type-options' in blind:
        cannot_tell('content_type_options')
    else:
        add('content_type_options', codes.get('x-content-type-options', {}).get('nosniff') is True, 'S4')
    # WHATWG HTML 'The X-Frame-Options header' / RFC 7034: X-Frame-Options DENY or SAMEORIGIN; ALLOW-FROM is
    # not supported. HTML ignores X-Frame-Options when an enforced CSP has frame-ancestors
    # (CSP3 section 6.4.2), so that directive decides whenever it is present.
    enforced = [p for p in codes.get('content-security-policy', {}).get('policies', []) if p]
    # An unreadable CSP may hold frame-ancestors that overrides any X-Frame-Options.
    if 'content-security-policy' in blind:
        cannot_tell('frame_policy')
    elif any('frame-ancestors' in policy for policy in enforced):
        add('frame_policy', frame_ancestors_protect(enforced), 'S3')
    elif 'x-frame-options' in blind:
        cannot_tell('frame_policy')
    else:
        add('frame_policy', codes.get('x-frame-options', {}).get('value') in ('deny', 'sameorigin'), 'S3')
    # W3C Referrer Policy section 4.1 (header); unknown tokens are ignored, so 'invalid' sets
    # no policy. Section 4.2 lets a <meta name=referrer> set it instead, and html.meta is
    # not captured by this version of the crawl, so an absent header is capture_not_in_kit.
    # Section 3: 'unsafe-url' sends the full URL to every origin, and 'no-referrer-when-downgrade'
    # sends it to every https origin; neither is privacy-preserving: S4.
    referrer = codes.get('referrer-policy', {}).get('value')
    if 'referrer-policy' in blind:
        cannot_tell('referrer_policy')
    elif referrer in (None, 'invalid'):
        rows.append(verdict(check, 'referrer_policy', 'not_run', reason='capture_not_in_kit', counts=counts))
    else:
        add('referrer_policy', referrer not in ('unsafe-url', 'no-referrer-when-downgrade'), 'S4')
    # W3C Permissions Policy 'The Permissions-Policy HTTP header field': the Permissions-Policy header delivers the policy.
    if 'permissions-policy' in blind:
        cannot_tell('permissions_policy')
    else:
        add('permissions_policy', 'permissions-policy' in codes, 'S4')
    # WHATWG HTML 'Cross-origin opener policies': unsafe-none is the default.
    if 'cross-origin-opener-policy' in blind:
        cannot_tell('coop')
    else:
        add('coop', codes.get('cross-origin-opener-policy', {}).get('value')
            in ('same-origin', 'same-origin-allow-popups', 'noopener-allow-popups'), 'S4')
    # WHATWG Fetch 'Cross-Origin-Resource-Policy header': cross-origin opts out of the protection.
    if 'cross-origin-resource-policy' in blind:
        cannot_tell('corp')
    else:
        add('corp', codes.get('cross-origin-resource-policy', {}).get('value') in ('same-origin', 'same-site'), 'S4')
    # WHATWG Fetch 'CORS check': credentials with ACAO * are refused, so the pair is
    # a misconfiguration (S3); credentials with ACAO null admit sandboxed documents (S2).
    # An unreadable half decides only when the readable half leaves the verdict open.
    origin = codes.get('access-control-allow-origin', {}).get('value')
    credentials = codes.get('access-control-allow-credentials', {}).get('value') is True
    blind_origin = 'access-control-allow-origin' in blind
    blind_credentials = 'access-control-allow-credentials' in blind
    if blind_origin and (credentials or blind_credentials) or blind_credentials and origin in ('star', 'null'):
        cannot_tell('cors_credentials')
    elif credentials and origin == 'null':
        add('cors_credentials', False, 'S2')
    else:
        add('cors_credentials', not (credentials and origin == 'star'), 'S3')
    # RFC 9110 section 10.2.4 (Server): detailed product versions ease targeting: S4. A readable
    # version is a fail whatever the other header holds.
    disclosed = any(codes.get(name, {}).get('version_present') for name in ('server', 'x-powered-by'))
    if not disclosed and blind & {'server', 'x-powered-by'}:
        cannot_tell('version_disclosure')
    else:
        add('version_disclosure', not disclosed, 'S4')
    return rows
