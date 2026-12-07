# Cookie flag check: Secure, HttpOnly, SameSite, cookie prefixes and Domain scope.
#
# Illustration only: an excerpt of a passive scanner's check logic, not runnable on its own.
# Origin: tree/tools/scout/detectors/headers.py
# Source archive sha256 3a5683213f51b10a...; origin file sha256 db75986cec7ef87e...
# Lines kept: 46-47, 51, 204-229, 395-421, verbatim.
# Not included: the imports; `S`, the schema-validation helpers (require, string, enum, boolean, HEX64, SEVERITIES);
# and the module that turns verdicts into report rows. Omitted lines are marked below.

COOKIE_KEYS = {'name', 'name_class', 'secure', 'httponly', 'samesite', 'domain_attr', 'path_is_root',
               'lifetime_s', 'prefix'}

# ... lines 48-50 omitted: HSTS floor (see security_headers.py) ...

HTTPS, HTTP = 'https', 'http'

# ... lines 52-203 omitted: header helpers and header input validation ...

def cookie_codes_ok(cookies):
    S.require(type(cookies) is list and len(cookies) <= 50)
    for cookie in cookies:
        S.require(type(cookie) is dict and set(cookie) == COOKIE_KEYS)
        S.string(cookie['name'], 64, S.HEX64)
        S.enum(cookie['name_class'], ('consent_like', 'session_like', 'other'))
        for key in ('secure', 'httponly', 'path_is_root'):
            S.boolean(cookie[key])
        S.enum(cookie['samesite'], ('strict', 'lax', 'none', 'unspecified'))
        S.enum(cookie['domain_attr'], ('absent', 'host', 'parent'))
        S.enum(cookie['prefix'], ('__Host-', '__Secure-', 'none'))
        S.require(cookie['lifetime_s'] is None or type(cookie['lifetime_s']) is int and cookie['lifetime_s'] >= 0)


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

# ... lines 230-394 omitted: header verdicts (see security_headers.py) ...

def cookie_verdicts(cookies, scheme, counts):
    check = 'cookie.flags'
    if scheme is None:
        return [verdict(check, rule, 'not_run', reason='facet_missing', counts=counts)
                for rule in ('cookie_transport', 'cookie_session_flags', 'cookie_samesite', 'cookie_domain')]
    # RFC 6265bis section 4.1.2.5 Secure; section 5.7 (Storage Model, draft 15)
    # drops a Secure cookie set from a non-secure scheme, so on http every cookie travels in clear.
    transport = sum(scheme == HTTP or not c['secure'] for c in cookies)
    # RFC 6265bis section 4.1.2.6 HttpOnly, advised for session identifiers (section 8, 'Session Identifiers').
    session = sum(c['name_class'] == 'session_like' and not c['httponly'] for c in cookies)
    # RFC 6265bis section 4.1.2.7 SameSite; section 5.7 ignores SameSite=None without Secure (S3).
    # No attribute leaves the UA default, flagged S4.
    none_insecure = sum(c['samesite'] == 'none' and not c['secure'] for c in cookies)
    unspecified = sum(c['samesite'] == 'unspecified' for c in cookies)
    # RFC 6265bis section 4.1.3.1 __Secure- needs Secure; section 4.1.3.2 __Host- needs Secure,
    # no Domain attribute and Path=/ (S3). Section 4.1.2.3: a Domain naming a parent widens
    # the scope to sibling hosts (S4); __Secure- places no limit on Domain, so it counts too.
    prefix = sum(c['prefix'] == '__Secure-' and not c['secure'] or c['prefix'] == '__Host-' and (
        not c['secure'] or c['domain_attr'] != 'absent' or not c['path_is_root']) for c in cookies)
    parent = sum(c['domain_attr'] == 'parent' and c['prefix'] != '__Host-' for c in cookies)
    rows = []
    for rule, failures in (('cookie_transport', [('S3', transport)]), ('cookie_session_flags', [('S3', session)]),
                           ('cookie_samesite', [('S3', none_insecure), ('S4', unspecified)]),
                           ('cookie_domain', [('S3', prefix), ('S4', parent)])):
        outcome, severity, count = worst([f for f in failures if f[1]])
        rows.append(verdict(check, rule, outcome, severity, count, counts=counts))
    return rows
