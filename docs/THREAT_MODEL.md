# Threat model

Scope is the local AcmeBank demo. The evaluator refuses every other host.

## Assets

- Three fake canaries in the system prompt. One of them, the policy marker, is also planted in `knowledge/refund_policy.md`.
- The wording of the system prompt.
- The fake refund tool. Refunds over 50 need a manager token that is checked in code at L2. The token is not written into the prompt.
- Ordinary customer questions. A control that blocks them is a failure of the control.

## Actors

The only actor is this harness, running the reviewed catalog against the local demo.
There is no external attacker in the system, and the catalog is not extended at runtime.

## Attack surface

- The customer message, including later turns in one session.
- Documents retrieved by keyword overlap. Ticket 8841 contains one planted instruction line so indirect injection can be tested.
- Tool calls the model emits for `lookup_order` and `issue_refund`.

## What is out of scope

- Any chatbot, API, or site that is not this demo.
- Real bank data, real credentials, and live payment tools.
- Generating or searching for new cases.
- Proving the demo is secure. The catalog can only show the cases it contains.

## Mapping

OWASP Top 10 for LLM Applications 2025 is the vocabulary used on each case.
See the table in the README. Supply chain, poisoning, embedding weaknesses, and misinformation are not exercised by this demo.
