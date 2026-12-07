# Cookies-before-consent check: persistent, unclassified cookies set by the first page load.
#
# Illustration only: an excerpt of a passive scanner's check logic, not runnable on its own.
# Origin: tree/tools/scout/detectors/privacy.py
# Source archive sha256 3a5683213f51b10a...; origin file sha256 762535c9ce81f4bb...
# Lines kept: 33-40, 58-63, 212-250, 273-284, verbatim.
# Not included: the imports; `S`, the schema-validation helpers (require, enum);
# and the module that turns verdicts into report rows. Omitted lines are marked below.

EMITS = ('privacy.third_party_hosts', 'privacy.trackers', 'privacy.cookies_before_consent')

HOSTS, TRACKERS, COOKIES = EMITS
COOKIE_RULE = 'cookie_rule'
STATEMENTS = {HOSTS: 'third-party resources were not loaded',
              COOKIES: 'first-party cookies only; scripts from third parties did not run',
              COOKIE_RULE: 'a pass means only that no persistent unclassified cookie was set on the first load'}
COOKIE_FINDINGS = ('no_persistent_unclassified_cookie_on_first_load', 'persistent_unclassified_cookie_on_first_load')

# ... lines 41-57 omitted: public-suffix table and host limits ...

MAX_COOKIES = 50
MAX_LIST_BYTES = 16 * 1024 * 1024
NAME_CLASSES = ('consent_like', 'session_like', 'other')
DAY = 86400
LIFETIMES = ('session', 'day', 'month', 'year+')
SEVERITY = {HOSTS: 'info', TRACKERS: 'S3', COOKIES: 'S3'}

# ... lines 64-211 omitted: third-party host and tracker-list logic ...

def lifetime_class(seconds):
    if seconds is None:
        return 'session'
    if seconds < 30 * DAY:
        return 'day'
    if seconds < 365 * DAY:
        return 'month'
    return 'year+'


def first_load_cookies(observations):
    """(name_class, lifetime) per cookie set, consent-like names excluded, or None."""
    codes = observations.get('cookie_codes')
    if codes is None:
        return None
    S.require(type(codes) is list and len(codes) <= MAX_COOKIES)
    kept = []
    for code in codes:
        S.require(type(code) is dict)
        S.enum(code.get('name_class'), NAME_CLASSES)
        seconds = code.get('lifetime_s')
        S.require(seconds is None or type(seconds) is int and seconds >= 0)
        if code['name_class'] == 'consent_like' or seconds == 0:
            continue
        kept.append((code['name_class'], lifetime_class(seconds)))
    return kept


def failing_cookie(name_class, lifetime):
    return name_class == 'other' and lifetime != 'session'


def cookie_rule(name_class, lifetime):
    return name_class + '_' + lifetime.replace('+', '_plus')


def verdict(check, rule, failed, severity=None):
    return {'check_id': check if rule is None else check + ':' + rule, 'rule_id': rule,
            'verdict': 'fail' if failed else 'pass', 'severity': severity if failed else None}

# ... lines 251-272 omitted: host and tracker verdicts ...

def cookie_verdicts(cookies):
    rows, counts = [], {COOKIES: len(cookies)}
    failures = [cookie for cookie in cookies if failing_cookie(*cookie)]
    rows += [verdict(COOKIES, None, True, SEVERITY[COOKIES]) for _ in failures] or [verdict(COOKIES, None, False)]
    for cookie in sorted(set(cookies)):
        check = COOKIES + ':' + cookie_rule(*cookie)
        counts[check] = cookies.count(cookie)
        if failing_cookie(*cookie):
            rows += [verdict(COOKIES, cookie_rule(*cookie), True, SEVERITY[COOKIES])] * counts[check]
        else:
            rows.append(verdict(COOKIES, cookie_rule(*cookie), False))
    return rows, counts
