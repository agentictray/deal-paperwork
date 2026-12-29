# What your AI provider keeps

Security teams ask about you, then about the company behind your AI. The answer depends on the **model**, the **settings** and the **feature**, and it changes. So open the page today and copy the line into a file in the deal's folder, `[provider]-pages-[date].md`, with the link above it. Use that file as evidence, with `about` set to the provider and `url` to the link.

| Provider | Keeps and trains | Where it's stored and used | Its suppliers |
|---|---|---|---|
| OpenAI API | [Your data](https://developers.openai.com/api/docs/guides/your-data) | [Data residency](https://developers.openai.com/api/docs/guides/data-residency) | [List](https://openai.com/policies/sub-processor-list/) |
| Claude API | [API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) | [Data residency](https://platform.claude.com/docs/en/manage-claude/data-residency) | Search "Anthropic subprocessors" |
| Through AWS, Google or Azure | The cloud's own page for that model | The cloud's own page, by region | The cloud's list |
| Tracking, logs and error tools (PostHog, Sentry, Langfuse) | Their privacy page, and **your own code**: which text do you send them? | The region in your project's settings, not on their site | Their list |
| Anyone else | Search "[name] API data retention", on their own site | Same | Same |

## Traps we found, 28 December 2026
Check them again. They're examples of what to look for, not answers to copy.

- **The model changes the answer.** On the Claude API most conversations aren't kept by default, but some models need 30 days, Claude Opus 5.6 among them.
- **The feature changes the answer.** Uploaded files and batch jobs can stay after the reply is done, on both OpenAI and Claude.
- **The default country may be "anywhere".** Claude runs worldwide unless the request or the workspace says `us`. Look for `inference_geo` in the code.
- **Stored there, used elsewhere.** OpenAI lists regions where it stores data but doesn't promise to run the model there. Canada, Singapore, South Korea and the UK were on that list.
- **"Zero retention" isn't a setting you flip.** It needs the provider's yes. Say it only with the approval in hand.
- **The app isn't the API.** Terms for a personal ChatGPT or Claude account are different from the API's. If someone on the team pastes client data into a personal account, that's a gap.
- **A router adds a company.** If the code calls OpenRouter or a similar service, both it and the model's maker touch the data.
