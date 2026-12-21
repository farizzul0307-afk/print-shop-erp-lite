import sqlite3

SCHEMA = """
CREATE TABLE customer (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE material (
    code TEXT PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL,
    stock REAL NOT NULL DEFAULT 0,          -- cached balance
    reorder_level REAL NOT NULL DEFAULT 0);
CREATE TABLE product (code TEXT PRIMARY KEY, name TEXT NOT NULL, unit_price REAL NOT NULL);
CREATE TABLE bom (                           -- bill of materials
    product TEXT REFERENCES product(code), material TEXT REFERENCES material(code),
    qty_per_unit REAL NOT NULL, PRIMARY KEY (product, material));
CREATE TABLE sales_order (
    id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customer(id),
    status TEXT NOT NULL DEFAULT 'QUOTE');   -- QUOTE > CONFIRMED > PRODUCED > DELIVERED > INVOICED
CREATE TABLE order_line (
    order_id INTEGER REFERENCES sales_order(id), product TEXT REFERENCES product(code),
    qty INTEGER NOT NULL CHECK (qty > 0), PRIMARY KEY (order_id, product));
CREATE TABLE stock_move (                    -- the ledger: every change leaves a row
    id INTEGER PRIMARY KEY, material TEXT REFERENCES material(code),
    qty REAL NOT NULL, kind TEXT NOT NULL, ref TEXT);
CREATE TABLE invoice (
    id INTEGER PRIMARY KEY, order_id INTEGER UNIQUE REFERENCES sales_order(id),
    total REAL NOT NULL);
"""


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init(con):
    con.executescript(SCHEMA)
    return con
