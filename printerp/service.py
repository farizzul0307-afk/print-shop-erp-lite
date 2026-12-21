"""Business rules. Every rule here is one an ERP support person gets asked about."""


class ErpError(Exception):
    """A business rule stopped the action. The message says why."""


ORDER_FLOW = ["QUOTE", "CONFIRMED", "PRODUCED", "DELIVERED", "INVOICED"]


def _order(con, order_id):
    row = con.execute("SELECT * FROM sales_order WHERE id=?", (order_id,)).fetchone()
    if row is None:
        raise ErpError(f"Order {order_id} does not exist")
    return row


def _require(con, order_id, status, action):
    order = _order(con, order_id)
    if order["status"] != status:
        raise ErpError(
            f"Cannot {action} order {order_id}: status is {order['status']}, needs {status}")
    return order


def post_move(con, material, qty, kind, ref=None):
    """Write a ledger row and update the cached balance together."""
    if con.execute("SELECT 1 FROM material WHERE code=?", (material,)).fetchone() is None:
        raise ErpError(f"Unknown material {material}")
    con.execute("INSERT INTO stock_move(material, qty, kind, ref) VALUES (?,?,?,?)",
                (material, qty, kind, ref))
    con.execute("UPDATE material SET stock = stock + ? WHERE code=?", (qty, material))


def goods_receipt(con, material, qty, ref="GR"):
    if qty <= 0:
        raise ErpError("Goods receipt quantity must be positive")
    post_move(con, material, qty, "RECEIPT", ref)


def create_order(con, customer_id, lines):
    """lines: {product_code: qty}. Starts as a QUOTE."""
    if not lines:
        raise ErpError("An order needs at least one line")
    cur = con.execute("INSERT INTO sales_order(customer_id) VALUES (?)", (customer_id,))
    for product, qty in lines.items():
        con.execute("INSERT INTO order_line VALUES (?,?,?)", (cur.lastrowid, product, qty))
    return cur.lastrowid


def requirements(con, order_id):
    """Material needed for the whole order, from the bill of materials."""
    rows = con.execute(
        """SELECT b.material, SUM(b.qty_per_unit * l.qty) AS need
           FROM order_line l JOIN bom b ON b.product = l.product
           WHERE l.order_id=? GROUP BY b.material""", (order_id,)).fetchall()
    return {r["material"]: r["need"] for r in rows}


def shortages(con, order_id):
    out = {}
    for material, need in requirements(con, order_id).items():
        have = con.execute("SELECT stock FROM material WHERE code=?", (material,)).fetchone()[0]
        if have < need:
            out[material] = need - have
    return out


def confirm(con, order_id):
    _require(con, order_id, "QUOTE", "confirm")
    con.execute("UPDATE sales_order SET status='CONFIRMED' WHERE id=?", (order_id,))


def produce(con, order_id):
    """Issue materials to the job. All or nothing."""
    _require(con, order_id, "CONFIRMED", "produce")
    short = shortages(con, order_id)
    if short:
        detail = ", ".join(f"{m} short by {q:g}" for m, q in sorted(short.items()))
        raise ErpError(f"Cannot produce order {order_id}: {detail}")
    for material, need in requirements(con, order_id).items():
        post_move(con, material, -need, "ISSUE", f"ORDER {order_id}")
    con.execute("UPDATE sales_order SET status='PRODUCED' WHERE id=?", (order_id,))


def deliver(con, order_id):
    _require(con, order_id, "PRODUCED", "deliver")
    con.execute("UPDATE sales_order SET status='DELIVERED' WHERE id=?", (order_id,))


def invoice(con, order_id):
    _require(con, order_id, "DELIVERED", "invoice")
    total = con.execute(
        """SELECT SUM(l.qty * p.unit_price) FROM order_line l
           JOIN product p ON p.code = l.product WHERE l.order_id=?""", (order_id,)).fetchone()[0]
    cur = con.execute("INSERT INTO invoice(order_id, total) VALUES (?,?)", (order_id, round(total, 2)))
    con.execute("UPDATE sales_order SET status='INVOICED' WHERE id=?", (order_id,))
    return cur.lastrowid


# ---- reports a support person runs when someone says "the numbers look wrong" ----

def low_stock(con):
    return con.execute(
        "SELECT code, name, stock, reorder_level FROM material WHERE stock <= reorder_level ORDER BY code"
    ).fetchall()


def reconcile(con):
    """Compare each cached balance with the sum of its ledger rows."""
    return con.execute(
        """SELECT m.code, m.stock AS cached, COALESCE(SUM(s.qty), 0) AS ledger
           FROM material m LEFT JOIN stock_move s ON s.material = m.code
           GROUP BY m.code HAVING ABS(cached - ledger) > 1e-9 ORDER BY m.code""").fetchall()


def stuck_orders(con):
    """Orders that are not finished, with the next step they are waiting for."""
    nxt = {"QUOTE": "confirm", "CONFIRMED": "produce", "PRODUCED": "deliver", "DELIVERED": "invoice"}
    rows = con.execute("SELECT id, status FROM sales_order WHERE status != 'INVOICED' ORDER BY id").fetchall()
    return [(r["id"], r["status"], nxt[r["status"]]) for r in rows]
