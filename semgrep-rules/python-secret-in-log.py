# AI-assisted, reviewed by me, 8 Dec 2026.
# Fictional test code for the rule python-secret-in-log.
# "Field Notes" is an invented garden-records API. It is not from a real project.
import logging

from flask import current_app

log = logging.getLogger("fieldnotes")


def sign_in(form):
    # ruleid: python-secret-in-log
    log.info("sign-in attempt user=%s password=%s", form["username"], form["password"])


def after_login(gardener, token):
    # ruleid: python-secret-in-log
    logging.debug(f"issued token {token} to {gardener.name}")


def reset(gardener):
    # ruleid: python-secret-in-log
    current_app.logger.warning("reset for %s, new password %s", gardener.name, gardener.password)


def api_client_setup(api_key):
    # ruleid: python-secret-in-log
    print("using key", api_key)


def after_login_ok(gardener):
    # ok: python-secret-in-log
    log.info("password reset email sent to %s", gardener.email)


def token_stats(token_count):
    # ok: python-secret-in-log
    log.info("issued %d tokens today", token_count)


def sign_in_ok(form):
    # ok: python-secret-in-log
    log.info("sign-in attempt user=%s", form["username"])
