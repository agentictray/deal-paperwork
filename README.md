# deal-paperwork

**You sell AI to companies. This writes the papers they ask for before they sign.**

![The page for the buyer's CFO: $4,200 a month today, $2,100 a month with you, paid back in month 3](assets/deal-paperwork.jpg)

## Install

Paste this to your AI agent:

```
Install the skill from https://github.com/agentictray/deal-paperwork and run it on my-deal
```

Or in your terminal:

```bash
npx skills add agentictray/deal-paperwork
```

Free. Works in Claude Code, Codex and Cursor.

`my-deal` is a folder with what you have: your price, your contract, your privacy policy, their security form. It tells you what's missing.

## What you get

- **CFO page:** what they pay today, what they'd pay with you, and when they get it back.
- **Security answers:** the 12 questions security teams ask, or their own form, filled in from your files.
- **Price:** two options with a maximum bill.
- **Pilot:** one page to sign, with dates and what counts as a pass.
- **Contract check:** the 6 lines an AI contract needs, with the words to add.
- **Practice:** it plays their CFO, so you hear the hard questions first.

## Ask it

- `Run deal-paperwork on my-deal`
- `Does this deal pay back? Write the page for their CFO`
- `Fill in form.xlsx from my documents`
- `They want to try it. Write the pilot`
- `Play their CFO and read my page`

## Good to know

- Every answer comes from your files or from a person you name. When something is missing, it says so.
- It never sends, submits or signs anything.
- Your AI agent reads the files, so check that your plan is right for client documents.
- It isn't a lawyer. Have one read the contract lines.

[See a full deal](examples/demo-deal). [Where the questions and numbers come from](skills/deal-paperwork/references/evidence.md).

MIT license. Made by [Traiano](https://github.com/agentictray).
