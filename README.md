# print-shop-erp-lite

A tiny order-to-invoice system for a book printer, written in plain Python with SQLite. It follows the flow most ERP systems share:

**quote → confirm → produce (issue materials) → deliver → invoice**

I built it to practise the business rules behind ERP support questions such as "why can't I invoice this order?" and "why does the stock number look wrong?". It is a learning project, not a real ERP.

All names, prices and quantities are invented. No real company data is used.

## Try it

```
python -m printerp init          # create demo.db with 3 quotes and 4 materials
python -m printerp stuck         # which orders are waiting, and for what
python -m printerp confirm 3
python -m printerp produce 3     # blocked: COV250 short by 100, PAP80 short by 20000
python -m printerp shortages 3
python -m printerp receive PAP80 20000
python -m printerp receive COV250 100
python -m printerp produce 3
python -m printerp deliver 3
python -m printerp invoice 3
python -m printerp low-stock
python -m printerp reconcile
```

Needs Python 3.9 or newer and nothing else. Run the tests with `python -m unittest discover`.

## Rules it enforces

- An order moves one step at a time. You cannot invoice before delivery, invoice twice, or skip confirmation.
- Production issues material from the bill of materials. If anything is short, nothing is issued and the order stays CONFIRMED.
- Every stock change writes a row to a ledger. `reconcile` compares each cached balance with its ledger and reports any difference, for example after someone edits a balance directly.

## Files

| File | What it holds |
|---|---|
| `printerp/db.py` | Tables: customers, materials, products, bill of materials, orders, ledger, invoices |
| `printerp/service.py` | The business rules and the support reports |
| `printerp/cli.py` | The command line |
| `tests/test_flow.py` | Nine tests covering the flow, shortages, receipts and reconciliation |
| `docs/support-playbook.md` | Common "it doesn't work" situations and how to check each one |

## Limits

One user, no prices by customer, no partial deliveries, no tax, no returns. A real system needs all of these.

MIT License.
