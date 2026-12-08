# AI-assisted, reviewed by me, 8 Dec 2026.
# Fictional test code for the rule flask-hardcoded-signing-key.
# "Field Notes" is an invented garden-records API. It is not from a real project.
import os

import jwt
from flask import Flask, current_app

app = Flask(__name__)

# ruleid: flask-hardcoded-signing-key
app.config["SECRET_KEY"] = "garden-key"

# ruleid: flask-hardcoded-signing-key
app.secret_key = "changeme"

# ruleid: flask-hardcoded-signing-key
app.config.update(JWT_SECRET_KEY="dev-only-key")

SIGNING_KEY = "tomato"


def issue_token(gardener_id):
    # ruleid: flask-hardcoded-signing-key
    return jwt.encode({"sub": gardener_id}, "hunter2", algorithm="HS256")


def issue_token_const(gardener_id):
    # ruleid: flask-hardcoded-signing-key
    return jwt.encode({"sub": gardener_id}, SIGNING_KEY, algorithm="HS256")


def read_token(token):
    # ruleid: flask-hardcoded-signing-key
    return jwt.decode(token, key="hunter2", algorithms=["HS256"])


# ok: flask-hardcoded-signing-key
app.config["SECRET_KEY"] = os.environ["FIELDNOTES_SECRET_KEY"]

# ok: flask-hardcoded-signing-key
app.config["SESSION_COOKIE_NAME"] = "fieldnotes"


def issue_token_ok(gardener_id):
    # ok: flask-hardcoded-signing-key
    return jwt.encode({"sub": gardener_id}, current_app.config["SECRET_KEY"], algorithm="HS256")


def read_token_ok(token):
    # ok: flask-hardcoded-signing-key
    return jwt.decode(token, os.environ["FIELDNOTES_SECRET_KEY"], algorithms=["HS256"])
