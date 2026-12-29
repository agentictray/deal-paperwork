# Owlhour support agent: security answers

Owlhour. Last changed 28 December 2026.

## 1. Do you train AI on our data?

No. We don't train on it, and our suppliers may not either.

Written in: Our contract

## 2. Where does our data go, and who touches it?

Three companies: Anthropic writes the replies, Amazon Web Services stores the data in Ireland, and Sentry gets error reports with the ticket text removed.

Written in: Privacy policy

## 3. How long is our data kept?

30 days with us, then it's deleted. Anthropic keeps its own copy for 30 days. That's its rule for the model we use.

Written in: Our contract; Anthropic data retention page (https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)

## 4. What can the agent do alone, and what can it never do?

It reads tickets and writes replies, with its own login. It can't issue refunds, delete tickets or email anyone who hasn't written first.

Written in: Security notes, on request

## 5. When does a person have to say yes?

For any refund and any reply about a legal threat. If nobody answers in 4 hours, the ticket stays with your team.

Written in: Security notes, on request

## 6. What if a hidden text tricks the agent?

We tested 6 hidden instructions on 20 December 2026. One worked: white text inside a PDF. We fixed it the next day and ran all 6 again. None worked.

Written in: Trick test, 20 December 2026, on request

## 7. Can we see everything it did?

Yes. For every action: the time, the ticket, what it read, what it wrote and who approved it. Kept for 12 months.

Written in: Security notes, on request

## 8. How do we stop it?

Settings, Agent, Pause. Any of your admins can press it. New replies stop within 10 seconds.

Written in: Security notes, on request

## 9. What happens to our data when we leave?

You get a CSV of every conversation. We delete everything within 30 days, backups included.

Written in: Our contract

## 10. If something goes wrong, when do you tell us?

Within 48 hours of finding out, by email and phone.

Written in: Our contract

## 11. Who at your company can see our data?

Two people, Ana and Tom. Both sign in with a hardware key.

Written in: Security notes, on request

## 12. Has an outside auditor checked you?

No, not yet. We don't have a SOC 2 report.

Not in place yet. What we're doing: an outside auditor starts our SOC 2 Type 1 check on 1 February 2027 and gives us the report, by 28 May 2027. Until then: These 12 answers, and our last trick test on request.

## Does alone

- Read support tickets
- Write and send replies to people who wrote first

## Only after a person says yes

- Send a refund for approval
- Reply to a legal threat

## Can never do

- Issue a refund
- Delete a ticket
- Email anyone who hasn't written first

## Every company that touches your data

| Company | What for | What it sees | Stored in | Used in |
|---|---|---|---|---|
| Anthropic | Writes the replies | The ticket text | United States | United States |
| Amazon Web Services (AWS) | Hosting and database | Tickets, replies, logs | Ireland | Ireland |
| Sentry | Error reports | Error details, no ticket text | Germany | Germany |
