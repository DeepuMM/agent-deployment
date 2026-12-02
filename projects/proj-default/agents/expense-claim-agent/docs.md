Checks whether an employee's **expense or travel claim** is within the expense policy: hotel nights, meal days,
flight class, receipts and the submission deadline. It is a Microsoft Foundry **hosted agent** of the
**proj-default** project, and the first agent whose skills come from a **toolbox**: the skill
`expense-claim-check` (its steps, the limits table and a checking script) is served by the toolbox `expense-policy`.

**Owner:** finance platform team · **Status:** test

#### Calling the agent

`POST /ai/proj-default/expense-claim-agent/responses`

```json
{ "input": "I stayed 2 nights in a hotel in Chiang Mai at 3,000 THB per night. Is that within policy?" }
```

The answer is the `text` of the `message` item in `output`: within policy or not, the limit, and by how much the
claim is over in total. Pass the same `conversation` ID on each call for a multi-turn conversation.

#### Not covered

Approving claims (the employee's approver decides), submitting claims or checking their status. Questions outside
expense claims are declined.
