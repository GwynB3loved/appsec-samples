# AI-assisted, reviewed by me, 8 Dec 2026.
# Fictional test code for the rule python-sqli-formatted-query.
# "Field Notes" is an invented garden-records API. It is not from a real project.
import sqlite3

from flask import request
from sqlalchemy import text

from fieldnotes.db import db
from fieldnotes.models import Plot


def find_gardener_fstring(name):
    query = f"SELECT id, name FROM gardeners WHERE name = '{name}'"
    # ruleid: python-sqli-formatted-query
    return db.session.execute(text(query)).fetchone()


def find_plot_percent(plot_code):
    # ruleid: python-sqli-formatted-query
    return db.session.execute(text("SELECT * FROM plots WHERE code = '%s'" % plot_code))


def find_seed_format(seed_name):
    sql = "SELECT * FROM seeds WHERE name = '{}'".format(seed_name)
    cur = sqlite3.connect("seeds.db").cursor()
    # ruleid: python-sqli-formatted-query
    cur.execute(sql)
    return cur.fetchall()


def search_seeds():
    term = request.args.get("q", "")
    # ruleid: python-sqli-formatted-query
    return db.session.execute(text("SELECT * FROM seeds WHERE name LIKE '%" + term + "%'"))


def find_gardener_bound(name):
    # ok: python-sqli-formatted-query
    return db.session.execute(text("SELECT id, name FROM gardeners WHERE name = :name"), {"name": name}).fetchone()


def find_seed_qmark(seed_name):
    conn = sqlite3.connect("seeds.db")
    # ok: python-sqli-formatted-query
    return conn.execute("SELECT * FROM seeds WHERE name = ?", (seed_name,)).fetchall()


def find_plot_orm(plot_code):
    # ok: python-sqli-formatted-query
    return Plot.query.filter_by(code=plot_code).first()
