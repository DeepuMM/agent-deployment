---
name: expense-claim-check
description: Checks whether a specific expense or travel claim is within the expense policy limits (hotel, meals, flights, receipts, submission deadline). Use when an employee gives amounts, nights, days or dates and asks if a claim is allowed.
---
# Expense claim check

Use this skill when an employee describes a concrete claim (an amount, a number of nights or days, a date) and asks
whether it is within policy. For general policy questions, answer from your instructions instead.

1. Find the claim's category in `references/limits.md` (hotel, meals, flight class, receipts, submission deadline).
2. When the claim has amounts, run `scripts/check_claim.py` to compare it with the limit:
   `python scripts/check_claim.py --category <category> --amount <amount per night or day> [--units <nights or days>]`
   Categories: `hotel-domestic` (THB per night), `hotel-international` (USD per night), `meals-domestic` (THB per day).
   It prints JSON: `within_policy`, `limit`, `over_by` and `total_over`.
3. Answer in two or three sentences: within policy or not, the limit that applies (quote it as in
   `references/limits.md`), and by how much the claim is over in total, if it is.
4. If the claim has no receipt and is over 500 THB, say a receipt is required. If the expense is more than 30 days
   old, say it can no longer be claimed.

Never approve a claim yourself: say whether it is within policy; the approver decides.
