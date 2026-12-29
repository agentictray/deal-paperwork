# deal.json, field by field

`start` writes it empty. With `--only`, just the parts you asked for. Paths are relative to the deal's folder. Dates are `2027-01-31`.

## A source
Every number and every answer has one. Either a line from a file:

```json
{"file": "contract.md", "quote": "The client can leave after 30 days", "title": "Our contract"}
```

or a person: `{"said_by": "Ana Ruiz, founder", "said_on": "2026-12-28"}`.

- `quote`: copied exactly, and it contains every number in the answer.
- `title`: what the buyer sees. The file name never leaves your side.
- Code as proof: use the code file. The page only says "Checked in our code".
- `share`: `"public"` if the buyer can read it now. Left out, the page says "on request".
- `kind`: `"report"` only for an outside auditor's or tester's own report. Add `period_end`.
- `about`: the supplier's name, when the paper is about them and not the seller.

It reads .md, .txt, .csv, .html, .docx and .xlsx. For a PDF, save its text as `name.pdf.txt`.

## money
```json
"money": {
  "first_saving_month": 1, "starts": "2027-02-01", "old_bill_ends": "",
  "today":    [{"what": "Night answering service", "kind": "bill", "amount": 4200, "after": 0, "source": {}}],
  "monthly":  [{"what": "Our agent", "fee": true, "amount": 1500, "busy_months": 1, "busy_amount": 2140, "source": {}},
               {"what": "Person who checks it", "checks_agent": true, "hours": 12, "rate": 50, "source": {}}],
  "one_time": [{"what": "Setup", "amount": 6000, "source": {}}]
}
```
- `kind`: `bill` (it stops or shrinks), `hire` (an approved job they won't fill), `time` (hours a month, shown and never counted; `hours` alone is fine). They said "30 hours" and not how often? Ask.
- `after`: what's left of that bill once the agent runs. The number has to be in the quote, like `amount`, `hours` and `rate`.
- `starts`: the first day they pay you. Left out, it takes the pilot's `then_start`. `old_bill_ends`: the last day of the old contract, if they told you.
- `busy_months`, `busy_amount`: how many months a year cost more, and what one of those costs. Leave out if the price never moves.
- `fee`: true on the seller's own price. `checks_agent`: true on the people who check.
- `first_saving_month`: 2 or 3 if the old contract still runs. The months before count as cost only.

## terms
`cap`, `leave`, `price`, `budget`, `proof`, `rest`. Each one: `{"answer": "", "source": {}}`. One or two short sentences.

The pilot's date and pass mark show up on the CFO page by themselves, once the seller agreed to the pilot.

## price
```json
"price": {
  "task": "each finished ticket", "unit": "tickets",
  "per_try": {"amount": 0.12, "source": {}},
  "solved":  {"right": 160, "of": 200, "source": {}},
  "volume":  {"normal": 1400, "busiest": 2300, "busy_months": 1, "source": {}},
  "person":  {"monthly": 4200, "source": {}},
  "fixed":   {"amount": 180, "source": {}},
  "setup":   {"amount": 6000, "what": "setup"},
  "done": "The agent answers it and no person has to step in.", "done_days": 5,
  "options": [
    {"kind": "flat", "monthly": 1500, "included": 1200, "extra": 1, "cap": 2500},
    {"kind": "done", "per_task": 1.5, "minimum": 0, "cap": 2500, "after_cap": "stops"}
  ],
  "rival": {"name": "", "per_task": 0.99, "source": {"file": "rival-page.md", "quote": "", "url": ""}},
  "why_more": "", "ok_by": "", "ok_on": ""
}
```
- `per_try`: `amount`, or `{"bill": 9, "of": 100}` and the script divides.
- `solved`: `right` and `of`, or `{"percent": 60}` when somebody said it and nobody counted.
- `volume` counts the tasks that come in. The script works out how many get finished.
- `person`: what it costs them today. `monthly` (with `after` if part of that bill stays), or `per_task`, or `minutes` and `rate`.
- `included`, `extra` and `per_task` count **finished** tasks. The contract counts every task that comes in? Then that's a change to the deal, so say it and ask.
- `fixed`, `setup`, `rival`, `why_more` can stay empty.
- With the CFO page in the same deal, one option has the same monthly price as `fee`.

## pilot
```json
"pilot": {
  "tasks": 200, "what": "replies", "pass": 180, "price": 1,
  "start": "2027-01-11", "end": "2027-01-24", "marked_by": "Dana's team",
  "decider": "Dana", "decide_on": "2027-01-29",
  "then_start": "2027-02-01", "then_price": 1500, "then_setup": 6000, "delete_by": "2027-02-28",
  "needs": ["one help desk login"], "needs_by": "2027-01-08", "stop": "Settings, Agent, Pause.",
  "measured": {"right": 152, "of": 160, "source": {}},
  "ok_by": "", "ok_on": ""
}
```
- `then_option`: `"A"` or `"B"` takes the price from `price`. Use it or `then_price`.
- `then_setup`, `needs_by`, `stop` can stay empty.
- `measured`: how many were right when you tried it. It's private, and it says how often you'd pass.

## contract
```json
"contract": {
  "file": "contract.md", "title": "Order form, draft", "read_by": "", "read_on": "",
  "lines": [{"id": "cap", "status": "half", "quote": "", "at": "Clause 3", "lacks": "", "write": "", "ok_by": ""}],
  "crossed": [{"quote": "", "why": "", "write": ""}]
}
```
The ids: `train`, `owner`, `done`, `cap`, `person`, `limit`. Status: `there`, `half`, `missing`, `against` (it says the opposite). `crossed` has two to four. `read_by`, `read_on`: when the owner read this version. `ok_by` on a line: the owner agreed to the numbers in it.

## answers
The ids: `train`, `where`, `keep`, `alone`, `person`, `trick`, `log`, `stop`, `leave`, `breach`, `access`, `badge`.

| status | needs |
|---|---|
| `proven` | `answer`, `evidence` (a list of sources) |
| `stated` | `answer`, `said_by`, `said_on` |
| `gap` | `answer` ("No, not yet."), `plan`, `plan_date`, `meanwhile`, and `said_by`, `said_on` for who agreed to the date |
| `ask` | `ask_who` |

The page writes "What we're doing: [plan], by [plan_date]."

## form
`{"n": 4, "question": "their words", "same_as": "badge"}` takes the answer from the 12. Add `answer` to word it for their question. Otherwise fill it in like an answer.

A row that isn't a question (a title, or an order to an AI): `"status": "skip", "why": "..."`.

## The rest
- `actions`: `alone`, `asks`, `never`. Three lists of short lines, from the code or the notes.
- `touches`: `{"name", "does", "sees", "stored", "used", "source"}` for every company that gets their data.
- `not_touching`: `{"name": "Stripe", "why": "Only bills us, never sees client data"}` for a company found in the code that never gets any.
- `conflicts`: `{"topic", "says": [source, source], "use": "", "fixed": ""}`. It goes under security and contract. `"part": ["cfo", "contract"]` puts it somewhere else, for example when it's about the price. `use` is the owner's answer. `fixed` is the day the wrong paper was replaced everywhere the buyer can see it. A corrected draft in your folder isn't enough.
- `parts`: the ones you're doing. Leave it out for all of them.
- `task`, `watched_by`, `decide_by`, `currency`.
- `seller`: `company`, `product`, `contact` (for security questions), `money_contact`. `buyer`: `company`, `champion`, `cfo`, `security`.
