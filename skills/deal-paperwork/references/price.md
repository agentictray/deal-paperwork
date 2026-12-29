# The price

Work it out from two numbers you can check: what one finished task costs the seller, and what it costs the buyer today. Everything between them is room to agree.

## 1. What one finished task costs you
Failed tries cost money too, so divide by the ones that worked:

> one try $0.12, and 60 of 100 get finished: $0.12 / 0.60 = $0.20 for each finished task

- `per_try`: last month's AI bill divided by the tasks it ran.
- `solved`: run 50 or more old tasks and count the ones no person had to finish. `{"right": 60, "of": 100}`.
- `fixed`: what one client costs each month even if nothing happens. Hosting, support, the logs.

Never counted it? Then the first job is to count, not to pick a price. Give them the 50 tasks as homework and say what you'd need back.

## 2. What it costs them today
The bill they pay for it (`monthly`), or minutes and an hourly rate **they** told you (`minutes`, `rate`). No bill and no answer? Ask: "Who does this today, and how long does one take?" Never fill in an average wage.

## 3. How many
`volume`: a normal month and the busiest one, from the buyer. The busiest month is where a price breaks. A flat price loses money for you, and a price per task scares them.

## 4. Two options, one ceiling on each
| | A. One price a month | B. Pay only for finished work |
|---|---|---|
| Who likes it | Finance, it fits a budget | A buyer who doesn't trust it yet |
| Set | `monthly`, `included`, `extra` for each one over | `per_task`, a `minimum` if you need one |
| The line | "Never more than $X in a month" | "If a person has to finish it, you pay nothing" |

- Start B near a third of what it costs them today. That's a starting point, not a law. The script shows it with the price under which you lose money. Rivals are lower? Go closer to them, and stay above what it costs you.
- `included` for A: a bit more than a normal month, so a normal bill has no extras. `extra`: at or under B's price.
- Both ceilings: over the busiest month, with some room. 10% more work shouldn't stop it.
- The ceiling (`cap`) isn't optional. Pick what happens there: it stops and tells them (`"after_cap": "stops"`), or it goes on for free (`"free"`).
- Setting it up is work too. Put it in `setup`, on its own line. If they pay it before they know it works, they'll ask why.
- A and B should cost about the same in a normal month. The page shows from how many tasks A is cheaper.

## 5. When it's done
One sentence both sides would read the same way. It says who decides, and how long you wait:

> A ticket is finished when the agent answers it, no person has to step in, and the customer doesn't write back about it within 3 days.

Then `done_days`: how many days they have to say "this one isn't". Check these before they do:
- The same person asks again the next day. One task or two?
- The agent hands it to a person halfway. That's not finished.
- It's finished but wrong. That's what the days are for.
- They want the list. Have one: task, date, result.

## The other price
A rival's price goes in `rival` only from the rival's own page, with its link and date in the source. It never goes on the buyer's page. You're more expensive? One sentence that says why goes in `why_more`, and it has to be true. No sentence? Lower the price.

Never quote what "the market" charges from memory. Those prices move every few months.

## Reading the result
- **You keep under half in a normal month:** one hard client eats the rest.
- **No price works:** a person does it for less than it costs you. Pick a slower task. A better pitch won't fix it.
- **Option B stops in the busiest month:** say it now, with the number. Finding out in December is worse.
