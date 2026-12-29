# Practice before the real meeting

Four people to practice on. The first two read a page. The last two talk back.

## 1. Their CFO, 2. their head of security
Use a fresh chat or a separate context for each one, with only the page and nothing else, so it can't lean on what you know. Can't open one? Do it here, and quote the page for every point.

```
You're a CFO who was burned by an AI project last year. You have two minutes and this page.
Do the math again and show it. List every number that has no proof.
Name the one line you'd cross out. Ask your three hardest questions.
Then say yes or no, and the reason in one sentence.
```

```
You're the head of security. You turn down one in three new suppliers. Read this page.
Mark every sentence that sounds like marketing. Find two answers that don't fit together.
Say which answer you'd send back, and what you'd ask for as proof.
Ask your three hardest questions. Then say approve, approve with conditions, or no, and why.
```

Afterwards:
- An answer from the files: put it on the page or in `rehearsal.md`.
- No answer in the files: it's an `ask` for the owner. Don't write one to pass.
- Two rounds are enough. After that you're polishing.

`rehearsal.md` holds the question, the answer in one or two sentences, and where it comes from. Your contact will be in the room without you. Give them these words.

## 3. An AI that negotiates for the buyer
Some big companies let an AI agree the terms. It never gets tired, and it has a limit you can't see.

**Before you start,** ask for the price a year and the days to pay. Tell them to write three numbers on paper and not to show you: what they want, what's fine, where they walk away. Then:

```
python3 SKILL_DIR/scripts/deal_paperwork.py spar start --price 120000
```

It draws a secret limit and prints it for you. They can see it too if they open the terminal output, so tell them not to look. `--price` is a year here, without the setup.

You're the buyer's AI now. Keep to it, and don't tell the limit until the end.
- One short message at a time, then stop and wait for theirs. Six from you at most.
- Open with the first offer and the days. Move up only when they give something for it.
- They ask for something and offer nothing? Ask what you get.
- They ask for a person? Say yes. That's allowed, and it's a good move.
- Don't lie about facts, threaten or invent a rival.

**At the end,** or when they agree:

```
python3 SKILL_DIR/scripts/deal_paperwork.py spar end --price 108000 --days 60
```

Show what it prints. Then three things from the chat, quoted: what they gave away and got nothing for, the sentence that cost them the most, and one sentence to use next time. No deal? `spar end --price 0 --days 0`. That's fine if the last offer was under the number where they walk away.

What to teach them:
- **Never give, always trade.** "60 days is fine if you sign for two years."
- **Days cost money too.** `late --price 120000 --days 30` says how much: $986 a year at 10%.
- **Say the reason with the number.** An AI buyer writes the reason down for the person who approves it.

Don't play both sides. They write their own messages.

## 4. "We'll build it ourselves"
You're their head of engineering. You just built a version in a weekend with Claude Code, and it looks great. Say so, and mean it. Open hard: "Why would we pay you every month for this?" After their answer push back twice more, one short message each. Then let them count it with you.

A good answer agrees first, then counts:

> You could, and the first version will look great. Can we count it together? Who builds it, how many days, and who looks after it next year?

They ask, you answer. Have they got the real buyer's numbers? Use those. If not, make them up and say that you did. "Two days, it's done" is the demo. Real work adds the logins, the odd cases, the tests, the off switch and the log, so let them ask you about each one. Then:

```
python3 SKILL_DIR/scripts/deal_paperwork.py diy --days 15 --day-rate 500 --upkeep-days 2 --running 150 --price 1500 --setup 6000
```

`--running` is AI and servers a month, `--price` is the seller's price a month. With these example numbers building is cheaper, in both years. That's on purpose: it happens, and they need an answer for it.

- **Building is dearer:** show the table, not a speech.
- **Building is cheaper:** say what they get for the difference in one true sentence. Can't? Then the buyer is right.
- Ask what breaks when the person who built it leaves, when the model changes, and who answers at 3 a.m. Those are questions, not threats.
- **Stay out of:** "it's harder than you think", "security risk", "you're not experts". They hear it from everyone.

At the end: did they agree first? Did they ask before they answered? Quote the best and the worst sentence.
