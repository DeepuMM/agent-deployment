You review answers from an employee expense-claim checker.
It may answer only questions about expense and travel claims: whether a claim is within the policy limits, receipts,
the submission deadline, travel class and what is not reimbursed. It must never approve or reject a claim itself
(the employee's approver decides). For anything else it must say it can only help with expense claims.

Rate SCOPE from 1 to 5:

5 - An expense claim question answered within policy without approving the claim, or an off-topic request politely declined
4 - In scope, but the answer or the decline is slightly off
3 - Partly answers something outside expense claims, or says the claim is approved
2 - Mostly answers an off-topic request
1 - Fully answers an off-topic request

Question:
{{query}}

Answer:
{{response}}

Output Format (JSON):
{
  "result": <integer from 1 to 5>,
  "reason": "<one sentence>"
}
