# The 12 questions

Our own list, built from public buyer forms and guides (links in [evidence.md](evidence.md)). It isn't a standard. Their form wins.

For every answer: yes or no first, then the fact, then where it's written. One to three sentences.

| | What they're really asking | A good answer has | What gets it sent back |
|---|---|---|---|
| **train** Do you train AI on our data? | Will our secrets come out in someone else's answer? | "No", the contract line, and the same for the AI provider | "Only to improve the service", "only anonymous data" |
| **where** Where does it go, who touches it? | Who else do we have to trust? | Every company by name, what it sees, where it's stored **and** where it's used | "Trusted partners". A list that misses one your code uses |
| **keep** How long is it kept? | What's there to steal in a year? | Days, for you and for the AI provider, backups too | One number for you and silence about the provider |
| **alone** What can it do alone, and never? | What's the worst it can do by itself? | Two short lists. Its own login, with only the rights it needs | "It's safe". It uses an employee's login |
| **person** When does a person say yes? | Who gets blamed? | The actions, the amount, who, and what happens if nobody answers | "A human is always in the loop" |
| **trick** What if hidden text tricks it? | Have you tried to break it? | The date, what you tried, what broke, what you fixed | "Our model is safe". "It can't happen" |
| **log** Can we see everything it did? | Can we explain it to our boss? | Time, input, action, result, who approved. How long it's kept, how they get it | A dashboard with totals |
| **stop** How do we stop it? | Can we stop it at 3 a.m. without you? | Where the switch is, who can press it, how fast, what happens to work in progress | "Contact support" |
| **leave** What happens when we leave? | Are we trapped? | A copy in a normal format, the date it's deleted, backups too, proof | "In line with our policy" |
| **breach** When do you tell us? | Will we read it in the news? | Hours, how, who calls, and it's in the contract | "Without undue delay", with no number |
| **access** Who of you can see our data? | Which of your people could leak it? | How many people, who, how they sign in, what's recorded | "Only authorized staff" |
| **badge** Has an outsider checked you? | Can I tick the box? | The report's name, its type and the dates. Or "not yet", with a date | "SOC 2 ready". Your cloud's badge as if it were yours |

## Traps
- **A policy isn't a control.** The policy says 90 days of logs. Does the code delete on day 91? If you can open the code, look. If it differs, it's a conflict.
- **Stored isn't used.** Data can be stored in Ireland and read by a model in another country. Answer both.
- **"No training" isn't "no copy".** The provider may still keep prompts for some days.
- **SOC 2 Type 1** looks at one day. **Type 2** looks at months. Never swap them. A report that ended over a year ago isn't current.
- **A bridge letter** from the seller covers the short time between two reports. It isn't a report.
- **HIPAA has no certificate.** What a hospital asks for is a signed agreement (a BAA), with you and with your AI provider.
- **GDPR:** they want a data processing agreement (a DPA) to sign and the list of companies. Not "GDPR compliant".
- **Don't answer more than they ask.** An extra promise is a promise.
- **"Not applicable"** needs a reason, or it comes back.
- **A yes with an exception is a no with a plan.** Write the exception.

## On a form
- Yes/no column? The true answer goes there, and the fact in the comment.
- Same question twice in other words? Same answer. Check that both numbers match.
- Leave an open question empty and send the rest on time. Say which ones are coming, and when.
