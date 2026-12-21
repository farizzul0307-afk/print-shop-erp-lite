import argparse
import sys

from . import db, seed, service as svc

DEMO_DB = "demo.db"


def _show(rows, headers):
    if not rows:
        print("(nothing to report)")
        return
    table = [headers] + [[str(x) for x in r] for r in rows]
    widths = [max(len(r[i]) for r in table) for i in range(len(headers))]
    for n, row in enumerate(table):
        print("  ".join(c.ljust(w) for c, w in zip(row, widths)))
        if n == 0:
            print("  ".join("-" * w for w in widths))


def main(argv=None):
    p = argparse.ArgumentParser(prog="printerp")
    p.add_argument("--db", default=DEMO_DB)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create the demo database with invented data")
    for name in ("confirm", "produce", "deliver", "invoice", "shortages"):
        sub.add_parser(name).add_argument("order", type=int)
    gr = sub.add_parser("receive", help="goods receipt")
    gr.add_argument("material")
    gr.add_argument("qty", type=float)
    sub.add_parser("low-stock")
    sub.add_parser("reconcile")
    sub.add_parser("stuck")
    a = p.parse_args(argv)

    con = db.connect(a.db)
    try:
        if a.cmd == "init":
            db.init(con)
            seed.load(con)
            print(f"Created {a.db} with 3 customers, 4 materials and 3 quotes.")
        elif a.cmd in ("confirm", "produce", "deliver", "invoice"):
            getattr(svc, a.cmd)(con, a.order)
            con.commit()
            print(f"Order {a.order}: {a.cmd} done.")
        elif a.cmd == "shortages":
            s = svc.shortages(con, a.order)
            _show([(m, f"{q:g}") for m, q in sorted(s.items())], ["material", "short by"])
        elif a.cmd == "receive":
            svc.goods_receipt(con, a.material, a.qty)
            con.commit()
            print(f"Received {a.qty:g} of {a.material}.")
        elif a.cmd == "low-stock":
            _show([tuple(r) for r in svc.low_stock(con)], ["code", "name", "stock", "reorder"])
        elif a.cmd == "reconcile":
            _show([tuple(r) for r in svc.reconcile(con)], ["material", "cached", "ledger"])
        elif a.cmd == "stuck":
            _show(svc.stuck_orders(con), ["order", "status", "waiting for"])
    except svc.ErpError as e:
        print(f"Blocked: {e}", file=sys.stderr)
        return 1
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
