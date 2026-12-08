# AI-assisted, reviewed by me, 8 Dec 2026.
# Fictional test code for the rule flask-debug-enabled.
# "Field Notes" is an invented garden-records API. It is not from a real project.
from flask import Flask

app = Flask(__name__)

# ruleid: flask-debug-enabled
app.config["DEBUG"] = True

# ruleid: flask-debug-enabled
app.debug = True


def run_local_debug():
    # ruleid: flask-debug-enabled
    app.run(host="0.0.0.0", port=8080, debug=True)


def run_safe():
    # ok: flask-debug-enabled
    app.run(host="127.0.0.1", port=8080)


def run_debug_off():
    # ok: flask-debug-enabled
    app.run(port=8080, debug=False)


# ok: flask-debug-enabled
app.config["TESTING"] = True
