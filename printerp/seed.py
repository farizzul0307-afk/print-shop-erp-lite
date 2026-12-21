"""Invented demo data. No real company, customer or price is used."""
from . import service as svc


def load(con):
    con.executemany("INSERT INTO customer(id, name) VALUES (?,?)",
                    [(1, "Northlight Publishing"), (2, "Bluebird Books"), (3, "Harbour Press")])
    con.executemany("INSERT INTO material(code, name, unit, reorder_level) VALUES (?,?,?,?)",
                    [("PAP80", "Offset paper 80gsm", "sheet", 2000),
                     ("COV250", "Cover board 250gsm", "sheet", 500),
                     ("INK-K", "Black ink", "kg", 5),
                     ("GLUE", "Binding glue", "kg", 10)])
    con.executemany("INSERT INTO product VALUES (?,?,?)",
                    [("BK-PB", "Paperback, 200 pages", 4.50),
                     ("BK-NB", "Notebook, 80 pages", 2.20)])
    con.executemany("INSERT INTO bom VALUES (?,?,?)",
                    [("BK-PB", "PAP80", 100), ("BK-PB", "COV250", 1), ("BK-PB", "INK-K", 0.02), ("BK-PB", "GLUE", 0.01),
                     ("BK-NB", "PAP80", 40), ("BK-NB", "COV250", 1), ("BK-NB", "INK-K", 0.01)])
    for code, qty in [("PAP80", 30000), ("COV250", 400), ("INK-K", 20), ("GLUE", 12)]:
        svc.post_move(con, code, qty, "OPENING", "seed")
    svc.create_order(con, 1, {"BK-PB": 200})
    svc.create_order(con, 2, {"BK-NB": 300})
    svc.create_order(con, 3, {"BK-PB": 500})
    con.commit()
