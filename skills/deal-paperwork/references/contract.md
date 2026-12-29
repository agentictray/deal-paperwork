# The 6 lines in the contract

Read the whole contract. For each line, copy the exact words into `quote`, or mark it `missing`. If it says half of it, mark it `half` and write what's not there in `lacks`. If it says the opposite, mark it `against`: the page says "write instead" and not "add". Put the clause number in `at`, a lawyer looks for it.

| id | The line | It's there when it says | Often only half |
|---|---|---|---|
| `train` | You don't train on their data | You don't, and your suppliers don't | Only "we", nothing about the AI provider |
| `owner` | Who owns what the agent makes | The client owns the output. You keep the software | "Our intellectual property", nothing about the output |
| `done` | When a task counts as done | Who decides, how many days they have, what isn't billed | "Completed tasks", with no meaning |
| `cap` | A ceiling on the monthly bill | A number, and what happens when it's reached | A price per task and no maximum |
| `person` | What needs a person's yes | The actions by name: refunds, payments, deleting, legal | "Human oversight" |
| `limit` | The most you'd owe, and their data when they leave | An amount, and the number of days to delete, backups included | Only one of the two |

`quote` can be a list when the two halves are in different places. A flat price with everything included still needs `cap`: "never more than" is the line they look for.

## What to write when it's missing
Under 40 words, in the contract's own words for "client" and "service". What's true today and in their notes goes in plain. Anything the owner has to choose goes in [brackets]: days, amounts, names. Starting points:

- **train:** [Seller] doesn't use the client's data to train any AI model, and doesn't let its suppliers do it.
- **owner:** What the agent makes for the client belongs to the client. [Seller] keeps its software and its instructions.
- **done:** A task is done when [what both can see]. The client has [5] working days to say it isn't. A task a person has to finish isn't billed.
- **cap:** The client never pays more than [amount] in a month. At [80]% [seller] warns them. At 100% the agent stops, unless [name] raises it in writing.
- **person:** The agent never [refunds, pays, deletes] by itself. A person at the client says yes first.
- **limit:** The most [seller] owes in a year is [what the client paid in 12 months]. When the client leaves, their data is deleted within [30] days, backups included.

`train` and `person` are promises about how the agent works. The code or the notes don't back them yet? Put the whole line in brackets, starting with "only if it's true:", and ask.

A flat price with everything included? `done` still matters, but write it about the work and not the bill: when they can say it isn't right, and what you do then.

`limit`: "kept for 180 days" with nothing about leaving is half at best. Say so in `lacks`.

## The lines they'd cross out
Read it once more as a careful buyer. Pick the two that would cost them most, up to four if there are more bad ones, quote each one, say why in one sentence, and write the version they'd sign. Look for:
- a price you can raise whenever you want
- a contract that renews by itself, with a short window to leave
- money due before they know it works
- "as is", with nothing promised
- a right to use their data "to improve the service". That's training with a nicer name

## Limits
This finds words. It isn't legal advice, and other lines matter too. A lawyer reads the new ones before anyone signs. If it's the **buyer's** contract, do the same check, and send every change to a lawyer first.
