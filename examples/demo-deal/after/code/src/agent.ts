import Anthropic from "@anthropic-ai/sdk";
import * as Sentry from "@sentry/node";

// Claude runs anywhere by default. The client was told United States.
const MODEL = { model: "claude-opus-5-6", inference_geo: "us" };
Sentry.init({ beforeSend: withoutTicketText });

const NEEDS_APPROVAL = ["refund", "legal_threat"];

export async function answer(ticket, settings, log) {
  if (settings.agent_paused) return;
  const reply = await write(ticket);
  if (NEEDS_APPROVAL.includes(ticket.kind)) return pendingApproval(ticket, reply);
  await log.logAction({ at: new Date(), ticket: ticket.id, read: ticket.body, wrote: reply });
  return send(reply);
}
