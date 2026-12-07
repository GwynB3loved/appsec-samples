# Library version check: allowlisted JavaScript libraries matched against a pinned vulnerability feed.
#
# Illustration only: an excerpt of a passive scanner's check logic, not runnable on its own.
# Origin: tree/tools/scout/detectors/components.py
# Source archive sha256 3a5683213f51b10a...; origin file sha256 0bc9cb30bd500ba2...
# Lines kept: 40-63, 83-108, 134-192, 225-246, verbatim except comment lines 43, 51, reworded to drop internal references.
# Not included: the imports; `S`, the schema-validation helpers (require, SEVERITIES, Refused);
# and the module that turns verdicts into report rows. Omitted lines are marked below.

MARKUP_CAP = 200
FEED_MAX = 8 * 1024 * 1024
ITEM_KEYS = frozenset(('origin_class', 'integrity', 'crossorigin', 'library', 'version'))
# Copy of the crawl driver's allowlist; a test holds the two equal.
LIBRARIES = frozenset(('jquery', 'jquery-ui', 'jquery-migrate', 'jquery.validate', 'bootstrap', 'popper', 'react', 'react-dom', 'vue', 'angular', 'angularjs',
                       'lodash', 'underscore', 'moment', 'd3', 'three', 'swiper', 'slick', 'owl.carousel', 'gsap', 'alpine', 'htmx', 'axios', 'chart',
                       'select2', 'modernizr', 'require', 'backbone', 'ember', 'prototype', 'mootools', 'font-awesome', 'fontawesome', 'normalize',
                       'animate', 'tailwind', 'bulma', 'foundation', 'materialize', 'uikit', 'lightbox', 'fancybox', 'masonry', 'isotope', 'imagesloaded',
                       'hammer', 'leaflet', 'mapbox-gl', 'video', 'plyr', 'aos', 'lazysizes', 'polyfill', 'core-js', 'zepto', 'knockout', 'handlebars',
                       'mustache', 'dompurify', 'highlight', 'prism', 'clipboard', 'sweetalert2', 'toastr', 'datatables', 'flatpickr', 'quill', 'tinymce',
                       'ckeditor', 'recaptcha', 'wp-embed', 'wp-emoji-release', 'hoverintent'))
# Allowlist stem -> feed component name. The identity map in this build; a reviewer checks it against the pinned file.
NAME_MAP = {name: name for name in sorted(LIBRARIES)}
# sha256 (lowercase hex) of an approved feed file -> {source, version, size, licence, attribution}. Empty as delivered.
FEED_PINS = {}
PIN_FIELDS = ('source', 'version', 'size', 'licence', 'attribution')
FEED_SEVERITY = {'critical': 'S1', 'high': 'S2', 'medium': 'S3', 'low': 'S4'}
SRI_SEVERITY = 'S4'
# The fixed reason for an SRI/CORS outcome the codes cannot decide (no script kind or request mode is captured).
CORS_UNDECIDABLE = 'capture_not_in_kit'
CAPTURE_VERSION = re.compile(r'[0-9]+(?:[.][0-9]+){0,3}')
# No per-part digit limit: every version the capture admits parses. Callers bound the length (capture 64, feed 128).
BOUND = re.compile(r'([0-9]+(?:[.][0-9]+){0,5})(?:-([0-9A-Za-z-]{1,40}(?:[.][0-9A-Za-z-]{1,40}){0,9}))?(?:[+][0-9A-Za-z.-]{1,64})?')
CVE = re.compile(r'CVE-[0-9]{4}-[0-9]{4,7}')

# ... lines 64-82 omitted: advice text and detector wiring ...

def _numbers(text):
    return [int(part) for part in text.split('.')]


def version_key(text, width=6):
    """A sortable key: numeric parts as integers, zero-padded (1.2 == 1.2.0, 1.10 > 1.9); a pre-release sorts before its
    release, and pre-releases compare by semver precedence (numeric identifiers numerically and below alphanumeric ones)."""
    found = BOUND.fullmatch(text)
    S.require(found is not None)
    numbers = _numbers(found[1])
    S.require(len(numbers) <= width)
    numbers += [0] * (width - len(numbers))
    if found[2] is None:
        return (tuple(numbers), 1, ())
    tags = tuple((0, int(tag), '') if tag.isdigit() else (1, 0, tag) for tag in found[2].split('.'))
    return (tuple(numbers), 0, tags)


def in_range(version, advisory):
    """atOrAbove is inclusive, below is exclusive; a missing bound is open."""
    key = version_key(version)
    if advisory['atOrAbove'] is not None and key < version_key(advisory['atOrAbove']):
        return False
    if advisory['below'] is not None and key >= version_key(advisory['below']):
        return False
    return True

# ... lines 109-133 omitted: markup input validation ...

def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate key')
        out[key] = value
    return out


def _no_constant(token):
    raise ValueError('non-finite number')


def read_feed(site):
    """(rule, advisories by component) or (rule, None) for a feed that cannot be used."""
    if site.get('library_feed') is None:
        return 'feed_absent', None
    data = site['library_feed']
    S.require(type(data) is bytes)
    if len(data) > FEED_MAX:
        return 'feed_unreadable', None
    if hashlib.sha256(data).hexdigest() not in FEED_PINS:
        return 'feed_not_pinned', None
    try:
        feed = json.loads(data.decode('utf-8'), object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
        return None, feed_advisories(feed)
    except (ValueError, TypeError, KeyError, RecursionError, S.Refused):
        return 'feed_unreadable', None


def feed_advisories(feed):
    """Every severity word in the file must be known; the components NAME_MAP names keep bounds, severity and CVE ids only."""
    S.require(type(feed) is dict)
    wanted = set(NAME_MAP.values())
    out = {}
    for component, entry in feed.items():
        S.require(type(entry) is dict)
        vulnerabilities = entry.get('vulnerabilities', [])
        S.require(type(vulnerabilities) is list)
        for vulnerability in vulnerabilities:
            S.require(type(vulnerability) is dict and vulnerability.get('severity') in FEED_SEVERITY)
        if component not in wanted:
            continue
        advisories = []
        for vulnerability in vulnerabilities:
            bounds = {}
            for name in ('atOrAbove', 'below'):
                bound = vulnerability.get(name)
                S.require(bound is None or type(bound) is str and len(bound) <= 128)
                if bound is not None:
                    version_key(bound)
                bounds[name] = bound
            identifiers = vulnerability.get('identifiers') or {}
            S.require(type(identifiers) is dict)
            cves = identifiers.get('CVE') or []
            S.require(type(cves) is list and len(cves) <= 50 and all(type(c) is str and CVE.fullmatch(c) for c in cves))
            advisories.append(dict(bounds, severity=FEED_SEVERITY[vulnerability['severity']], cves=sorted(set(cves))))
        out[component] = advisories
    return out

# ... lines 193-224 omitted: Subresource Integrity check ...

def library_verdicts(items, site):
    rule, feed = read_feed(site)
    if feed is None:
        return [{'check_id': 'sec.library_versions', 'rule_id': rule, 'verdict': 'not_run', 'reason': 'not_in_kit', 'actual': {}}]
    verdicts = []
    counts = dict(libraries_checked=0, libraries_unknown=0, version_unknown=0)
    for _, item in items:
        if item['library'] == 'unknown':
            counts['libraries_unknown'] += 1
            continue
        if item['version'] is None:
            counts['version_unknown'] += 1
            continue
        counts['libraries_checked'] += 1
        matched = [a for a in feed.get(NAME_MAP.get(item['library']), []) if in_range(item['version'], a)]
        if matched:
            severity = min((a['severity'] for a in matched), key=S.SEVERITIES.index)
            verdicts.append({'check_id': 'sec.library_versions', 'rule_id': 'library_vulnerable', 'verdict': 'fail',
                             'severity': severity,
                             'actual': {'library': item['library'], 'advisories': len(matched), 'severity_max': severity,
                                        'cves': sorted({c for a in matched for c in a['cves']})}})
    return verdicts + [{'check_id': 'sec.library_versions', 'rule_id': None, 'verdict': 'pass', 'actual': counts}]
