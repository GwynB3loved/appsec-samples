# AI-assisted, reviewed by me, 8 Dec 2026.
# Fictional test code for the rule pyjwt-decode-without-verification.
# "Field Notes" is an invented garden-records API. It is not from a real project.
import jwt


def read_claims_unverified(token):
    # ruleid: pyjwt-decode-without-verification
    return jwt.decode(token, options={"verify_signature": False})


def read_claims_none_alg(token, key):
    # ruleid: pyjwt-decode-without-verification
    return jwt.decode(token, key, algorithms=["HS256", "none"])


def read_claims_old_api(token, key):
    # ruleid: pyjwt-decode-without-verification
    return jwt.decode(token, key, verify=False)


def read_claims_ok(token, key):
    # ok: pyjwt-decode-without-verification
    return jwt.decode(token, key, algorithms=["HS256"])


def read_claims_ok_required(token, key):
    # ok: pyjwt-decode-without-verification
    return jwt.decode(token, key, algorithms=["HS256"], options={"require": ["exp", "sub"]})


def read_header_only(token):
    # ok: pyjwt-decode-without-verification
    return jwt.get_unverified_header(token)
