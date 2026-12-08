# AI-assisted, reviewed by me, 8 Dec 2026.
# Fictional test code for the rule flask-object-load-without-owner-check.
# "Field Notes" is an invented garden-records API. It is not from a real project.
from flask import Flask, abort, jsonify, request
from flask_login import current_user, login_required

from fieldnotes.auth import verify_bearer
from fieldnotes.db import db
from fieldnotes.models import Note, Plot, SeedPacket

app = Flask(__name__)


@app.get("/notes/<int:note_id>")
@login_required
def read_note(note_id):
    # ruleid: flask-object-load-without-owner-check
    note = Note.query.get_or_404(note_id)
    return jsonify(note.to_dict())


@app.route("/plots/<plot_code>")
def read_plot(plot_code):
    # ruleid: flask-object-load-without-owner-check
    plot = Plot.query.filter_by(code=str(plot_code)).first()
    return jsonify(plot.to_dict())


@app.delete("/notes/<int:note_id>")
@login_required
def delete_note(note_id):
    # ruleid: flask-object-load-without-owner-check
    note = db.session.get(Note, note_id)
    db.session.delete(note)
    db.session.commit()
    return "", 204


# A connexion-style handler. The OpenAPI file binds it by operationId, so it has no decorator.
def get_seed_packet(packet_label):
    caller = verify_bearer(request.headers.get("Authorization"))
    if caller is None:
        abort(401)
    # ruleid: flask-object-load-without-owner-check
    packet = SeedPacket.query.filter_by(label=packet_label).first()
    return jsonify(packet.to_dict())


@app.get("/v2/notes/<int:note_id>")
@login_required
def read_note_scoped(note_id):
    # ok: flask-object-load-without-owner-check
    note = Note.query.filter_by(id=note_id, owner_id=current_user.id).first_or_404()
    return jsonify(note.to_dict())


@app.get("/v3/notes/<int:note_id>")
@login_required
def read_note_checked(note_id):
    # ok: flask-object-load-without-owner-check
    note = Note.query.get_or_404(note_id)
    if note.owner_id != current_user.id:
        abort(404)
    return jsonify(note.to_dict())


def get_seed_packet_scoped(packet_label):
    caller = verify_bearer(request.headers.get("Authorization"))
    if caller is None:
        abort(401)
    # ok: flask-object-load-without-owner-check
    packet = SeedPacket.query.filter_by(owner=caller, label=packet_label).first()
    return jsonify(packet.to_dict())


def load_note_for_report(note_id):
    # ok: flask-object-load-without-owner-check
    return Note.query.get(note_id)
