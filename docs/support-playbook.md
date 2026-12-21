# Support playbook

Typical questions a user might bring, and the check that answers each one. Commands are for this demo system.

| User says | Likely cause | Check |
|---|---|---|
| "I can't invoice order 5" | The order has not been delivered yet, or is already invoiced | `stuck` shows its status and the step it is waiting for |
| "Production won't start" | Not enough material for the bill of materials | `shortages 5` lists each material and the gap |
| "It worked after the delivery came in" | A goods receipt fixed the shortage | `receive MATERIAL QTY`, then `produce 5` again |
| "The stock number is wrong" | The cached balance and the ledger disagree | `reconcile` lists every material that differs |
| "Why did paper run out so fast?" | One large order issued most of it | The ledger rows for that material, grouped by `ref` |
| "What do we need to buy?" | Balances at or below reorder level | `low-stock` |

## How to work a ticket

1. Ask for the order number and what the user did last.
2. Reproduce it, or read the status and ledger.
3. Fix the data or the process, not just the symptom. Post a receipt rather than editing a balance.
4. Confirm with the user, and write down the cause so the next person finds it.
