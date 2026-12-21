import unittest

from printerp import db, seed, service as svc


def fresh():
    con = db.init(db.connect())
    seed.load(con)
    return con


class OrderFlow(unittest.TestCase):
    def test_full_flow_to_invoice(self):
        con = fresh()
        svc.confirm(con, 1)
        svc.produce(con, 1)
        svc.deliver(con, 1)
        inv = svc.invoice(con, 1)
        total = con.execute("SELECT total FROM invoice WHERE id=?", (inv,)).fetchone()[0]
        self.assertEqual(total, 900.0)  # 200 x 4.50

    def test_cannot_invoice_before_delivery(self):
        con = fresh()
        svc.confirm(con, 1)
        with self.assertRaisesRegex(svc.ErpError, "needs DELIVERED"):
            svc.invoice(con, 1)

    def test_cannot_invoice_twice(self):
        con = fresh()
        for step in (svc.confirm, svc.produce, svc.deliver, svc.invoice):
            step(con, 1)
        with self.assertRaises(svc.ErpError):
            svc.invoice(con, 1)

    def test_cannot_skip_confirmation(self):
        con = fresh()
        with self.assertRaisesRegex(svc.ErpError, "needs CONFIRMED"):
            svc.produce(con, 1)


class Stock(unittest.TestCase):
    def test_production_issues_material_by_bom(self):
        con = fresh()
        svc.confirm(con, 1)
        svc.produce(con, 1)
        paper = con.execute("SELECT stock FROM material WHERE code='PAP80'").fetchone()[0]
        self.assertEqual(paper, 30000 - 200 * 100)

    def test_shortage_blocks_production_and_changes_nothing(self):
        con = fresh()
        svc.confirm(con, 3)  # 500 paperbacks: needs 50000 paper and 500 covers, have 30000 and 400
        with self.assertRaisesRegex(svc.ErpError, "COV250 short by 100"):
            svc.produce(con, 3)
        self.assertEqual(con.execute("SELECT stock FROM material WHERE code='PAP80'").fetchone()[0], 30000)
        self.assertEqual(con.execute("SELECT status FROM sales_order WHERE id=3").fetchone()[0], "CONFIRMED")

    def test_goods_receipt_fixes_shortage(self):
        con = fresh()
        svc.confirm(con, 3)
        svc.goods_receipt(con, "COV250", 100)
        svc.goods_receipt(con, "PAP80", 20000)
        svc.produce(con, 3)
        self.assertEqual(con.execute("SELECT status FROM sales_order WHERE id=3").fetchone()[0], "PRODUCED")

    def test_reconcile_is_clean_then_catches_a_manual_edit(self):
        con = fresh()
        svc.confirm(con, 1)
        svc.produce(con, 1)
        self.assertEqual(svc.reconcile(con), [])
        con.execute("UPDATE material SET stock = stock + 50 WHERE code='INK-K'")  # someone edits the balance directly
        bad = svc.reconcile(con)
        self.assertEqual([r["code"] for r in bad], ["INK-K"])

    def test_low_stock_report(self):
        con = fresh()
        self.assertEqual([r["code"] for r in svc.low_stock(con)], ["COV250"])  # 400 on hand, reorder at 500
        svc.confirm(con, 1)
        svc.produce(con, 1)  # glue 12 -> 10, now at its reorder level
        self.assertEqual([r["code"] for r in svc.low_stock(con)], ["COV250", "GLUE"])


if __name__ == "__main__":
    unittest.main()
