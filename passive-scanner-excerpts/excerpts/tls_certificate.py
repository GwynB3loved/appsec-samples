# TLS certificate check: validity window, host name, chain trust, key size and signature algorithm.
#
# Illustration only: an excerpt of a passive scanner's check logic, not runnable on its own.
# Origin: tree/tools/scout/detectors/tls_cert.py
# Source archive sha256 3a5683213f51b10a...; origin file sha256 5786a21e9493a54e...
# Lines kept: 10-16, 35-100, verbatim except comment line 87, reworded to drop internal references.
# Not included: the imports; `S`, the schema-validation helpers (require, HEX64);
# and the module that turns verdicts into report rows. Omitted lines are marked below.

ID = 'adapter.tls_cert'
NEEDS = ()
EMITS = ('tls.certificate',)
REASONS = ('expired', 'not_yet_valid', 'self_signed', 'untrusted_chain', 'name_mismatch', 'revoked', 'weak_signature', 'other_verify')
CODE_KEYS = {'valid_from_day', 'valid_to_day', 'days_left', 'issuer_class', 'authorized', 'names_match', 'name_count',
             'chain_length', 'key_type', 'key_bits', 'sig_alg', 'tls_version', 'ocsp_must_staple', 'issuer_key', 'subject_key'}
SIGS = ('sha1_rsa', 'sha256_rsa', 'sha384_rsa', 'sha512_rsa', 'sha1_ecdsa', 'sha256_ecdsa', 'sha384_ecdsa', 'sha512_ecdsa', 'other')

# ... lines 17-34 omitted: detector wiring and registry lookup ...

def codes_ok(value):
    if type(value) is not dict or set(value) != CODE_KEYS:
        return False
    number = lambda v, lo, hi: type(v) is int and lo <= v <= hi
    return (all(value[k] is None or number(value[k], -3650000, 3650000) for k in ('valid_from_day', 'valid_to_day', 'days_left'))
            and value['issuer_class'] in ('public', 'self_signed', 'private_ca')
            and type(value['authorized']) is bool and type(value['names_match']) is bool
            and number(value['name_count'], 0, 1000000) and number(value['chain_length'], 1, 1000000)
            and value['key_type'] in ('rsa', 'ec', 'other') and number(value['key_bits'], 0, 65536)
            and value['sig_alg'] in SIGS and value['tls_version'] in ('tls1_3', 'tls1_2', 'tls1_1', 'tls1_0', 'other')
            and (value['ocsp_must_staple'] is None or type(value['ocsp_must_staple']) is bool)
            and all(type(value[k]) is str and re.fullmatch(S.HEX64, value[k]) is not None for k in ('issuer_key', 'subject_key')))


def verdict(rule, outcome='fail', severity='S1', reason=None):
    return {'check_id': EMITS[0], 'rule_id': rule, 'verdict': outcome,
            'severity': severity if outcome == 'fail' else None,
            'actual': {} if reason is None else {'reason': reason}}


def primary(capture):
    page = capture.get('page') or {}
    S.require(type(page) is dict)
    observations = capture.get('observations', page.get('observations')) or {}
    line = capture.get('capture_line') or {}
    S.require(type(observations) is dict and type(line) is dict)
    if line.get('page_id') is not None:
        S.require(line['page_id'] == capture['page_id'])
    reason = observations.get('tls_reason', line.get('tls_reason'))
    S.require(reason is None or reason in (*REASONS, 'tls_not_used'))
    if reason == 'tls_not_used':
        return [verdict('tls_not_used', 'not_applicable', reason='tls_not_used')]
    if reason in REASONS:
        return [verdict(reason)]
    codes = observations.get('tls_codes', line.get('tls_codes'))
    if codes is None:
        return [verdict('tls_unavailable', 'not_run', reason='facet_missing')]
    S.require(codes_ok(codes))
    out = []
    # CA/Browser Forum Baseline Requirements 6.3.2; RFC 5280 4.1.2.5 and 6.1 (validity/path validation).
    days, start, end = (codes[k] for k in ('days_left', 'valid_from_day', 'valid_to_day'))
    if days is not None and days < 0:
        out.append(verdict('expired'))
    if None not in (days, start, end) and start > end - days:
        out.append(verdict('not_yet_valid'))
    if not codes['names_match']:
        out.append(verdict('name_mismatch'))
    if not codes['authorized'] or codes['issuer_class'] != 'public':
        out.append(verdict('untrusted_chain'))
    if days is not None and 0 <= days < 14:
        out.append(verdict('expires_soon', severity='S3'))
    elif days is not None and 14 <= days < 30:
        # Information uses a pass row; the schema has no information outcome.
        out.append(verdict('expiry_advisory', 'pass'))
    # CA/Browser Forum BR 6.1.5, 7.1.3; RFC 5280 4.1.1.2, 4.1.2.7 (algorithms/key material).
    if codes['key_type'] == 'rsa' and 0 < codes['key_bits'] < 2048 or codes['key_type'] == 'ec' and 0 < codes['key_bits'] < 256:
        out.append(verdict('short_key', severity='S4'))
    if codes['sig_alg'] in ('sha1_rsa', 'sha1_ecdsa'):
        out.append(verdict('sha1_signature', severity='S4'))
    if any(v['verdict'] == 'fail' for v in out):
        return out
    if None in (days, start, end) or codes['key_type'] == 'other' or codes['key_bits'] == 0 or codes['sig_alg'] == 'other':
        return [verdict('tls_unavailable', 'not_run', reason='facet_missing')]
    if out:
        return out
    return [verdict('certificate_valid', 'pass')]
