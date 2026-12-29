#!/usr/bin/env python3
"""deal-paperwork: what a company needs to see before it buys your AI, from what is really in place.

  python3 deal_paperwork.py start  --seller Acme --buyer Globex   write deal-paperwork/deal.json to fill in
  python3 deal_paperwork.py scan   path/to/code                   list the companies your code sends data to
  python3 deal_paperwork.py check  [part ...]                     do the math, look up every quote, list what's missing
  python3 deal_paperwork.py build  [part ...]                     write the pages (each one says DRAFT until its own part is clean)

  Parts: cfo, security, form, price, pilot, contract. Each works alone. No part named: the ones you started.

  python3 deal_paperwork.py diy    --days 15 --day-rate 500 ...   what it costs them to build it themselves
  python3 deal_paperwork.py late   --price 120000 --days 30       what it costs you when they pay later
  python3 deal_paperwork.py spar   start | end                    a practice deal against an AI buyer with a secret limit

Standard library only. Reads local files, sends nothing anywhere, never prints a secret.
"""
import argparse
import csv
import datetime
import html
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

VERSION = "1.0.1"
OUT = "deal-paperwork"
STATUSES = ("proven", "stated", "gap", "ask")

PARTS = [
    ("cfo", "CFO page"), ("security", "Security"), ("form", "Their form"),
    ("price", "Price"), ("pilot", "Pilot"), ("contract", "Contract"),
]
PART_IDS = [p for p, _ in PARTS]

QUESTIONS = [
    ("train", "Do you train AI on our data?"),
    ("where", "Where does our data go, and who touches it?"),
    ("keep", "How long is our data kept?"),
    ("alone", "What can the agent do alone, and what can it never do?"),
    ("person", "When does a person have to say yes?"),
    ("trick", "What if a hidden text tricks the agent?"),
    ("log", "Can we see everything it did?"),
    ("stop", "How do we stop it?"),
    ("leave", "What happens to our data when we leave?"),
    ("breach", "If something goes wrong, when do you tell us?"),
    ("access", "Who at your company can see our data?"),
    ("badge", "Has an outside auditor checked you?"),
]
TERMS = [
    ("cap", "The most it can cost"),
    ("leave", "If it doesn't work"),
    ("price", "If the price goes up"),
    ("budget", "Which budget"),
    ("proof", "How you'll know it works"),
    ("rest", "What it can't finish"),
]
TERM_ASK = {
    "cap": "What's the most you'd ever bill in a month, and what happens when it's reached?",
    "leave": "If they stop, what day are they out and what do they still owe?",
    "price": "How long is the price fixed, and how much warning do they get?",
    "budget": "Which line pays the old bill today, and whose is it?",
    "proof": "What will they see every month that shows it works?",
    "rest": "Who does the ones the agent can't finish, once the old bill is gone?",
}

# The six lines a careful buyer looks for. The pattern only helps to catch a line that was called missing too fast.
CLAUSES = [
    ("train", "You don't train on their data", r"\btrain|improve (?:the|our|its) (?:service|product|model|software)"),
    ("owner", "Who owns what the agent makes", r"\bown(?:s|ed|ership)?\b|belongs? to|intellectual property"),
    ("done", "When a task counts as done", r"counts? as|(?:is|are) (?:done|finished|solved|resolved|accepted|completed?) when|acceptance"),
    ("cap", "A ceiling on the monthly bill", r"never (?:bill|pay|more than)|(?:maximum|ceiling|cap|not exceed|up to a total)\b"),
    ("person", "What needs a person's yes", r"\bapprov|person (?:says|has to|must)|human review|confirm(?:s|ed)? by"),
    ("limit", "The most you'd owe, and their data when they leave", r"liab|damages|\bowes?\b|delet"),
]

BADGES = {
    "SOC 2": r"soc\s?-?2", "SOC 1": r"soc\s?-?1\b", "ISO 27001": r"(?:iso|iec)[\s/-]*(?:iec\s*)?27001",
    "ISO 42001": r"(?:iso|iec)[\s/-]*(?:iec\s*)?42001", "PCI DSS": r"\bpci\b", "HIPAA": r"\bhipaa\b",
    "FedRAMP": r"\bfedramp\b", "TX-RAMP": r"\btx-ramp\b", "HITRUST": r"\bhitrust\b", "GDPR": r"\bgdpr[\s-]+(?:compliant|certified|ready)",
    "penetration test": r"\bpen(?:etration)?[\s-]?test",
}
# A sentence that says a badge is missing or planned is fine without a report.
NOT_YET = re.compile(
    r"\b(?:don't|do not|doesn't|does not|haven't|have not|hasn't|has not|isn't|aren't|not)\s+(?:yet\s+)?(?:have|has|had|got|done|certified|audited|covered|been)\b|"
    r"\bno\s+(?:\w+\s+){0,2}(?:soc|iso|pen|hipaa|pci|outside|report|badge)|\byet\b|\b(?:planned|booked|scheduled|starts?|starting)\b", re.I)
EMPTY_WORDS = re.compile(
    r"military[- ]grade|bank[- ](?:level|grade)|100\s?% (?:secure|safe|accurate)|unhackable|fully compliant|"
    r"industry[- ]standard|industry[- ]leading|best[- ]in[- ]class|world[- ]class|state[- ]of[- ]the[- ]art|enterprise[- ]grade|"
    r"in progress|soc 2[ -](?:ready|aligned)|take (?:your )?security (?:very )?seriously|guarantee[sd]?\b", re.I)

# Companies that show up in the code of AI products: package names and hosts.
PROVIDERS = [
    # name, what for, package names, hosts
    ("OpenAI", "AI model", r"openai|@ai-sdk/openai|langchain[-_]openai|@langchain/openai", r"api\.openai\.com"),
    ("Anthropic", "AI model", r"anthropic|@anthropic-ai/[\w-]+|@ai-sdk/anthropic|langchain[-_]anthropic|@langchain/anthropic", r"api\.anthropic\.com"),
    ("Google (Gemini or Vertex)", "AI model", r"google-generativeai|google-genai|@google/genai|@google/generative-ai|@ai-sdk/google|google-cloud-aiplatform", r"generativelanguage\.googleapis\.com|aiplatform\.googleapis\.com"),
    ("Mistral", "AI model", r"mistralai|@mistralai/mistralai|@ai-sdk/mistral", r"api\.mistral\.ai"),
    ("Cohere", "AI model", r"cohere|cohere-ai", r"api\.cohere\.(?:ai|com)"),
    ("Groq", "AI model", r"groq|groq-sdk|@ai-sdk/groq", r"api\.groq\.com"),
    ("Together AI", "AI model", r"together|together-ai", r"api\.together\.(?:ai|xyz)"),
    ("Replicate", "AI model", r"replicate", r"api\.replicate\.com"),
    ("OpenRouter", "AI model router", r"@openrouter/[\w-]+", r"openrouter\.ai"),
    ("Vercel AI Gateway", "AI model router", r"@ai-sdk/gateway", r"ai-gateway\.vercel\.sh"),
    ("ElevenLabs", "AI voice", r"elevenlabs|@elevenlabs/[\w-]+", r"api\.elevenlabs\.io"),
    ("Deepgram", "speech to text", r"deepgram-sdk|@deepgram/sdk", r"api\.deepgram\.com"),
    ("AWS", "hosting or storage", r"boto3|aws-sdk|@aws-sdk/[\w-]+|github\.com/aws/aws-sdk-go[\w/.-]*", r"[\w.-]+\.amazonaws\.com"),
    ("Google Cloud", "hosting or storage", r"google-cloud-(?!aiplatform)[\w-]+|@google-cloud/[\w-]+", r"storage\.googleapis\.com|[\w-]+\.run\.app"),
    ("Microsoft Azure", "hosting or storage", r"azure-[\w-]+|@azure/[\w-]+", r"[\w-]+\.(?:openai\.azure|azurewebsites|blob\.core\.windows)\.(?:com|net)"),
    ("Vercel", "hosting", r"@vercel/(?:blob|kv|postgres|analytics|functions)", r"[\w-]+\.vercel\.app"),
    ("Cloudflare", "hosting or storage", r"wrangler|@cloudflare/[\w-]+", r"[\w.-]+\.(?:r2\.cloudflarestorage|workers)\.(?:com|dev)"),
    ("Supabase", "database", r"supabase|@supabase/[\w-]+", r"[\w-]+\.supabase\.co"),
    ("Neon", "database", r"@neondatabase/[\w-]+", r"[\w.-]+\.neon\.tech"),
    ("MongoDB Atlas", "database", r"", r"[\w.-]+\.mongodb\.net"),
    ("Upstash", "database", r"@upstash/[\w-]+|upstash-redis", r"[\w-]+\.upstash\.io"),
    ("Pinecone", "search over your data", r"pinecone|pinecone-client|@pinecone-database/pinecone", r"[\w.-]+\.pinecone\.io"),
    ("Firebase", "database", r"firebase|firebase-admin", r"[\w-]+\.firebaseio\.com"),
    ("Sentry", "error reports", r"sentry-sdk|@sentry/[\w-]+", r"[\w.-]+\.ingest(?:\.\w+)?\.sentry\.io"),
    ("Datadog", "logs", r"ddtrace|datadog|dd-trace|@datadog/[\w-]+", r"[\w.-]+\.datadoghq\.(?:com|eu)"),
    ("Langfuse", "AI logs", r"langfuse|langfuse-[\w-]+|@langfuse/[\w-]+", r"[\w.-]*cloud\.langfuse\.com"),
    ("LangSmith", "AI logs", r"langsmith", r"api\.smith\.langchain\.com"),
    ("Helicone", "AI logs", r"helicone|@helicone/[\w-]+", r"[\w.-]+\.helicone\.ai"),
    ("PostHog", "usage tracking", r"posthog|posthog-js|posthog-node", r"[\w.-]+\.posthog\.com"),
    ("Segment", "usage tracking", r"@segment/[\w-]+|analytics-python|segment-analytics-python", r"api\.segment\.io"),
    ("Mixpanel", "usage tracking", r"mixpanel|mixpanel-browser", r"api\.mixpanel\.com"),
    ("Intercom", "support chat", r"intercom-client|@intercom/[\w-]+", r"api\.intercom\.io"),
    ("Slack", "messages", r"slack-sdk|slack-bolt|@slack/[\w-]+", r"hooks\.slack\.com"),
    ("Twilio or SendGrid", "calls, texts, email", r"twilio|sendgrid|@sendgrid/[\w-]+", r"api\.(?:twilio|sendgrid)\.com"),
    ("Resend", "email", r"resend", r"api\.resend\.com"),
    ("Postmark", "email", r"postmark|postmarker", r"api\.postmarkapp\.com"),
    ("Stripe", "payments", r"stripe|@stripe/[\w-]+", r"api\.stripe\.com"),
    ("HubSpot", "customer records", r"@hubspot/api-client|hubspot-api-client", r"api\.hubapi\.com"),
    ("Clerk", "sign-in", r"@clerk/[\w-]+|clerk-backend-api", r"api\.clerk\.(?:com|dev)"),
    ("Auth0", "sign-in", r"auth0|auth0-python|@auth0/[\w-]+", r"[\w.-]+\.auth0\.com"),
    ("Composio", "tool connections", r"composio|composio-core|@composio/[\w-]+", r"backend\.composio\.dev"),
]
HINTS = [
    ("log", "a log of what it did", r"audit_?log|(?<![a-z])log_?action|action_?log|AuditEvent"),
    ("person", "a person says yes", r"needs?_?approval|require[sd]?_?approval|await_?approval|human_?in_?the_?loop|pending_?approval"),
    ("stop", "an off switch", r"kill_?switch|agent_?(?:enabled|paused|disabled)|pause_?agent|disable_?agent|stop_?agent"),
    ("leave", "deleting a client's data", r"delete_?(?:tenant|workspace|customer|account|org\w*)|purge_?\w+"),
    ("keep", "how long data stays", r"retention(?:_?days)?|expire_?after|ttl_?days"),
]
MANIFESTS = {"package.json", "requirements.txt", "pyproject.toml", "pipfile", "go.mod", "gemfile", "setup.py", "setup.cfg"}
CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rb", ".java", ".kt", ".php", ".rs", ".cs", ".yml", ".yaml", ".toml", ".tf"}
SKIP = {"node_modules", ".git", "dist", "build", ".next", "venv", ".venv", "__pycache__", "vendor", "target", OUT, "test", "tests", "__tests__"}


# ---------- reading ----------

def die(msg):
    sys.exit("deal-paperwork: " + msg)


def load(root):
    path = os.path.join(root, OUT, "deal.json")
    if not os.path.exists(path):
        die(f"no {OUT}/deal.json here. Run start first.")
    try:
        with open(path, encoding="utf-8") as f:
            deal = json.load(f)
    except ValueError as e:
        die(f"deal.json isn't valid JSON: {e}")
    if not isinstance(deal, dict):
        die("deal.json has to be one object.")
    return deal


def norm(text):
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    return re.sub(r"[\s*_`>|#]+", " ", text).strip().casefold()


def read_text(path):
    """Text of a document, or None with a reason when it can't be read here."""
    low = path.lower()
    if low.endswith((".docx", ".xlsx")):
        try:
            with zipfile.ZipFile(path) as z:
                parts = [n for n in z.namelist() if re.search(r"word/document\.xml|xl/sharedStrings\.xml|xl/worksheets/.*\.xml", n)]
                raw = " ".join(z.read(n).decode("utf-8", "replace") for n in parts)
        except (zipfile.BadZipFile, OSError):
            return None, "can't be opened"
        raw = re.sub(r"</w:p>|</si>|</row>", " ", raw)
        return html.unescape(re.sub(r"<[^>]+>", "" if low.endswith(".docx") else " ", raw)), None
    if low.endswith((".pdf", ".png", ".jpg", ".jpeg", ".webp")):
        for side in (path + ".txt", os.path.splitext(path)[0] + ".txt"):
            if os.path.exists(side):
                return read_text(side)
        return None, f"is a PDF or a picture. Save its text as {os.path.basename(path)}.txt next to it"
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return None, "isn't there"
    if low.endswith((".html", ".htm")):
        text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", text)))
    return text, None


NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers(text):
    out = set()
    for n in NUM.findall(text or ""):
        try:
            out.add(float(n.replace(",", "")))
        except ValueError:
            pass
    return out


WORDS = {w: float(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}


def numbers_in_quote(text):
    """Quotes can spell a number out ("thirty days" is rare, "two hours" isn't)."""
    out = numbers(text)
    out |= {v for w, v in WORDS.items() if re.search(rf"\b{w}\b", text or "", re.I)}
    return out


# ---------- checking ----------

class Notes:
    """stop = don't send yet. look = worth a second look."""

    def __init__(self, today=None):
        self.stop, self.look, self.today = [], [], today or datetime.date.today()


def s(x):
    return x if isinstance(x, str) else "" if x is None else str(x)


def check_source(root, src, label, notes, amount=None):
    """True when the source holds: a quote that is really in the file, or a person who said it."""
    if not isinstance(src, dict) or not src:
        notes.stop.append(f"{label}: no proof. Add the file and the line, or who said it and when.")
        return False
    if src.get("file"):
        path = src["file"] if os.path.isabs(s(src["file"])) else os.path.join(root, s(src["file"]))
        text, why = read_text(path)
        if text is None:
            notes.stop.append(f"{label}: {src['file']} {why}.")
            return False
        quote = s(src.get("quote"))
        if len(norm(quote)) < 8:
            notes.stop.append(f"{label}: copy the line from {src['file']} that proves it.")
            return False
        if norm(quote) not in norm(text):
            notes.stop.append(f'{label}: "{quote[:70]}" is not in {src["file"]}.')
            return False
        if amount is not None and float(amount) not in numbers(quote):
            notes.stop.append(f"{label}: the quote doesn't have the number {amount:g} in it.")
            return False
        return True
    if src.get("said_by") and src.get("said_on"):
        return True
    notes.stop.append(f"{label}: no proof. Add the file and the line, or who said it and when.")
    return False


def day(text):
    try:
        return datetime.date.fromisoformat(s(text))
    except ValueError:
        return None


def sentences(text):
    return [x for x in re.split(r"(?<=[.!?])\s+|\n+", text or "") if x.strip()]


def check_badges(label, text, evidence, notes, today):
    """A badge counts only with the auditor's own report about this company."""
    for sent in sentences(text):
        for name, pat in BADGES.items():
            if not re.search(pat, sent, re.I) or NOT_YET.search(sent):
                continue
            about_provider = [e for e in evidence if e.get("about") not in (None, "", "us")]
            if any(s(e["about"]).casefold() in sent.casefold() for e in about_provider):
                continue  # "AWS has SOC 2", said as AWS's
            reports = [e for e in evidence if e.get("kind") == "report" and e.get("about") in (None, "", "us")
                       and re.search(pat, s(e.get("quote")), re.I)]
            if not reports:
                extra = " A supplier's badge isn't yours." if about_provider else ""
                notes.stop.append(f"{label}: says {name}, but there's no report by an outside tester with that name in the quote.{extra}")
                continue
            two = re.search(r"type\s*(?:2|ii)\b", sent, re.I)
            if two and not any(re.search(r"type\s*(?:2|ii)\b", s(e.get("quote")), re.I) for e in reports):
                notes.stop.append(f"{label}: says Type 2, and the report's line doesn't.")
            for e in reports:
                end = day(e.get("period_end"))
                if not end:
                    notes.look.append(f"{label}: add the date the {name} report ends (period_end).")
                elif (today - end).days > 365:
                    notes.stop.append(f"{label}: the {name} report ended on {end}, over a year ago. Don't send it as current.")


def check_answer(root, a, label, notes, today):
    status, text = a.get("status"), s(a.get("answer"))
    evidence = [e for e in (a.get("evidence") or []) if isinstance(e, dict)]
    if status not in STATUSES:
        notes.stop.append(f"{label}: status has to be one of {', '.join(STATUSES)}.")
        return
    if status == "ask":
        notes.stop.append(f"{label}: nobody knows yet. Ask {s(a.get('ask_who')) or 'the owner'}.")
        return
    if not text.strip():
        notes.stop.append(f"{label}: the answer is empty.")
        return
    if status == "proven":
        if not evidence:
            notes.stop.append(f"{label}: marked proven with no file behind it.")
        good = [e for e in evidence if check_source(root, e, label, notes)]
        if good and len(good) == len(evidence):
            missing = numbers(text) - set().union(*(numbers_in_quote(s(e.get("quote"))) | numbers(s(e.get("title"))) for e in good))
            badge_digits = {2.0, 1.0, 27001.0, 42001.0} if any(re.search(p, text, re.I) for p in BADGES.values()) else set()
            missing -= badge_digits
            if missing:
                dates = [d for d in re.findall(r"\b\d{1,2} [A-Z][a-z]+ 20\d\d\b|\b[A-Z][a-z]+ \d{1,2},? 20\d\d\b|\b20\d\d-\d\d-\d\d\b", text) if numbers(d) & missing]
                what = dates + [f"{m:g}" for m in sorted(missing) if not any(m in numbers(d) for d in dates)]
                notes.stop.append(f"{label}: your answer says {' and '.join(what)}, and none of the quotes do.")
    if status == "stated" and not (a.get("said_by") and a.get("said_on")):
        notes.stop.append(f"{label}: write who said it and when.")
    if status == "gap":
        if not a.get("plan"):
            notes.stop.append(f"{label}: you don't have it. Say what you'll do, and by when.")
        when = day(a.get("plan_date"))
        if not when and a.get("plan"):
            notes.look.append(f"{label}: no date yet. A date is an answer, \"in progress\" isn't.")
        elif when and when < today:
            notes.stop.append(f"{label}: the date you promise ({when}) has passed.")
        elif when and not (a.get("said_by") and a.get("said_on")):
            notes.stop.append(f"{label}: who agreed to the date {when}?")
    whole = " ".join([text, s(a.get("meanwhile"))])
    check_badges(label, whole, evidence if status == "proven" else [], notes, today)
    for w in sorted({m.group(0).lower() for m in EMPTY_WORDS.finditer(whole)}):
        notes.look.append(f'{label}: "{w}" says nothing to a security team. Say what you do.')


def amount_of(line, label, notes):
    if line.get("hours") is not None and line.get("rate") is not None:
        val = line["hours"], line["rate"]
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 for v in val):
            return float(val[0] * val[1])
    val = line.get("amount")
    if isinstance(val, (int, float)) and not isinstance(val, bool) and val >= 0:
        return float(val)
    notes.stop.append(f"{label}: no amount.")
    return 0.0


def in_quote(line, keys, label, notes):
    src = line.get("source") or {}
    if not src.get("file"):
        return True
    missing = [line[k] for k in keys if number(line.get(k)) and float(line[k]) not in numbers_in_quote(s(src.get("quote")))]
    if missing:
        notes.stop.append(f"{label}: {', '.join(f'{x:g}' for x in missing)} isn't in the line you quote.")
    return not missing


def do_money(root, deal, notes):
    money = deal.get("money") or {}
    m = {"today": [], "monthly": [], "setup": [], "time": []}
    for line in money.get("today") or []:
        label = s(line.get("what")) or "A bill they pay today"
        only_hours = line.get("kind") == "time" and line.get("hours") is not None and line.get("rate") is None and line.get("amount") is None
        now = 0.0 if only_hours else amount_of(line, label, notes)
        after = line.get("after") or 0
        ok = check_source(root, line.get("source"), label, notes, line.get("amount")) and in_quote(line, ("hours", "rate", "after"), label, notes)
        quote = s((line.get("source") or {}).get("quote"))
        if not after and line.get("kind") == "bill" and re.search(r"\b(?:stays?|remains?|keep|continues?|except)\b", quote, re.I):
            notes.look.append(f"{label}: the line says something stays. How much? Put it in after.")
        if line.get("kind") == "bill" and ok and not re.search(r"invoice|bill|receipt|statement", f"{s((line.get('source') or {}).get('file'))} {s((line.get('source') or {}).get('title'))}", re.I):
            notes.look.append(f"{label}: this number comes from a talk, not from the invoice. Ask for last month's.")
        if line.get("kind") not in ("bill", "hire", "time"):
            notes.stop.append(f"{label}: kind has to be bill, hire or time.")
        row = {"what": label, "now": now, "after": float(after), "kind": line.get("kind"), "ok": ok, "source": line.get("source") or {}, "hours": line.get("hours") if only_hours else None}
        m["time" if line.get("kind") == "time" else "today"].append(row)
        if line.get("kind") == "hire":
            notes.look.append(f"{label}: a hire counts only if the job is approved. Ask to see it.")
    for key, dest in (("monthly", "monthly"), ("one_time", "setup")):
        for line in money.get(key) or []:
            label = s(line.get("what")) or key
            val = amount_of(line, label, notes)
            by_hours = line.get("hours") is not None
            ok = check_source(root, line.get("source"), label, notes, None if by_hours else line.get("amount")) and in_quote(line, ("hours", "rate"), label, notes)
            busy, busy_n = number(line.get("busy_amount")), line.get("busy_months")
            if (busy is None) != (busy_n is None) or (busy_n is not None and not (isinstance(busy_n, int) and 1 <= busy_n <= 12)):
                notes.stop.append(f"{label}: busy_months (1 to 12) and busy_amount go together.")
                busy = busy_n = None
            if busy is not None and not started(deal, "price") and busy not in numbers(s((line.get("source") or {}).get("quote"))):
                notes.look.append(f"{label}: {cash(deal, busy)} in a busy month is your own sum. Have the steps ready.")
            m[dest].append({"what": label, "amount": val, "ok": ok, "hours": line.get("hours"), "rate": line.get("rate"),
                            "check": bool(line.get("checks_agent")), "fee": bool(line.get("fee")), "busy": busy, "busy_n": busy_n})
    saved = sum(r["now"] - r["after"] for r in m["today"])
    now = sum(r["now"] for r in m["today"])
    cost = sum(r["amount"] for r in m["monthly"])
    peak = sum((r["busy"] - r["amount"]) * r["busy_n"] for r in m["monthly"] if r["busy"] is not None)
    once = sum(r["amount"] for r in m["setup"])
    fee = sum(r["amount"] for r in m["monthly"] if r["fee"])
    first = money.get("first_saving_month") or 1
    if not isinstance(first, int) or not 1 <= first <= 12:
        notes.stop.append("first_saving_month has to be a whole number from 1 to 12.")
        first = 1
    begins, ends = day(money.get("starts") or (deal.get("pilot") or {}).get("then_start")), day(money.get("old_bill_ends"))
    if begins and ends:
        free = ends + datetime.timedelta(days=1)
        real = max(1, (free.year - begins.year) * 12 + free.month - begins.month + (2 if free.day > begins.day else 1))
        if real != first:
            notes.stop.append(f"CFO page: you start on {begins} and the old bill runs until {ends}, so savings start in month {real}, not {first}.")
    paid_months = 12 - first + 1

    def year(share, monthly=None):
        total, rows, back = -once, [], None
        for n in range(1, 13):
            total += (saved * share if n >= first else 0) - (cost + peak / 12 if monthly is None else monthly)
            rows.append(round(total, 6))
        for n, t in enumerate(rows, 1):
            if t >= 0 and all(x >= 0 for x in rows[n - 1:]):
                back = n
                break
        return rows, back if saved > 0 else None

    rows, back = year(1.0)
    half_rows, half_back = year(0.5)
    m.update(now_total=now, saved=saved, cost=cost, once=once, fee=fee, first=first, rows=rows, back=back, year=rows[-1],
             half_year=half_rows[-1], half_back=half_back, with_agent=now - saved + cost,
             need=math.ceil(round((cost * 12 + peak + once) / (saved * paid_months) * 100, 6)) if saved > 0 else None,
             price_ceiling=fee + rows[-1] / 12 if fee else None, peak=peak, begins=begins)
    top = max([x for x in numbers(s(((deal.get("terms") or {}).get("cap") or {}).get("answer"))) if x > fee], default=None) if fee else None
    if top and back:
        worst = year(1.0, cost - fee + top)[0][-1]
        if worst < 0:
            notes.look.append(f"CFO page: at your ceiling of {cash(deal, top)} every month they'd be {cash(deal, -worst)} down after a year. The CFO will do that sum. Say what would make a bill that high.")
    if not m["today"]:
        notes.stop.append("CFO page: no bill on it. Ask: which invoice would you stop paying if this works?" +
                          (" Saved hours aren't money until a bill gets smaller." if m["time"] else ""))
    elif back is None:
        text = "CFO page: it doesn't pay back within 12 months, so don't send it yet."
        if m["price_ceiling"] is not None:
            text += (f" It would at {cash(deal, m['price_ceiling'])} a month." if m["price_ceiling"] > 0
                     else " No price fixes this one. Find a bigger bill.")
        notes.stop.append(text)
    if not any(r["check"] for r in m["monthly"]):
        notes.stop.append("CFO page: who checks the agent, and how many hours a month? Leave it out and the CFO finds it.")
    if not fee:
        notes.stop.append("CFO page: mark the line that is your own price with \"fee\": true.")
    return m


def in_contract(deal, src):
    src = src or {}
    known = s((deal.get("contract") or {}).get("file"))
    return bool(src.get("file")) and (src["file"] == known or bool(re.search(r"contract|agreement|order.?form|msa|terms", f"{src['file']} {s(src.get('title'))}", re.I)))


def do_terms(root, deal, notes):
    out = {}
    for key, name in TERMS:
        t = (deal.get("terms") or {}).get(key) or {}
        text = s(t.get("answer"))
        if not text:
            (notes.look if key == "rest" else notes.stop).append(f"CFO page, {name[0].lower() + name[1:]}: no answer yet. {TERM_ASK[key]}")
            out[key] = ("", False)
            continue
        ok = check_source(root, t.get("source"), f"CFO page, {name.lower()}", notes)
        if ok and (t.get("source") or {}).get("file"):
            missing = numbers(text) - numbers_in_quote(s(t["source"].get("quote")))
            if missing:
                notes.stop.append(f"CFO page, {name.lower()}: {', '.join(f'{x:g}' for x in sorted(missing))} isn't in the line you quote.")
                ok = False
        if ok and key in ("cap", "leave", "price") and not in_contract(deal, t.get("source")):
            notes.look.append(f"CFO page, {name[0].lower() + name[1:]}: somebody said it, but not in the contract. Put it there before you send this.")
        if key == "cap" and not re.search(r"stop|pause|tell|warn|free|nothing more", text, re.I):
            notes.look.append("CFO page, the most it can cost: say what happens when it's reached. It stops? It goes on for free?")
        out[key] = (text, ok)
    return out


def do_touches(root, deal, notes):
    rows = [t for t in deal.get("touches") or [] if isinstance(t, dict) and t.get("name")]
    for t in rows:
        check_source(root, t.get("source"), f"{t['name']} (touches their data)", notes)
        words = {"does": "what it does", "sees": "what it sees", "stored": "where it stores the data", "used": "where it uses the data"}
        empty = [k for k in words if not t.get(k)]
        if empty:
            notes.stop.append(f"{t['name']} touches their data. Missing: {', '.join(words[k] for k in empty)}.")
        unsure = [words[k] for k in words if re.fullmatch(r"\W*(?:unknown|not sure|tbd|todo|n/?a|none given|\?+)\W*", s(t.get(k)), re.I)]
        if unsure:
            notes.stop.append(f"{t['name']} touches their data, and nobody knows {', '.join(unsure)}. Ask them before you send the list.")
    scan_path = os.path.join(root, OUT, "scan.json")
    if os.path.exists(scan_path):
        with open(scan_path, encoding="utf-8") as f:
            found = json.load(f).get("companies", [])
        listed = " ".join(s(t["name"]) for t in rows).casefold()
        off = {s(x.get("name")).casefold() for x in deal.get("not_touching") or [] if isinstance(x, dict) and x.get("why")}
        for c in found:
            first_word = re.split(r"[ (]", c["name"])[0].casefold()
            names = {c["name"].casefold(), first_word}
            if first_word not in listed and not names & off:
                notes.stop.append(f"{c['name']} is in your code ({c['at'][0]}) and not on the list of who touches their data. "
                                  "Add it, or say why it never sees any.")
            elif re.search(r"tracking|logs|error", s(c.get("does"))) and not names & off:
                says = next((s(t.get("sees")) for t in rows if first_word in s(t["name"]).casefold()), "")
                notes.look.append(f"{c['name']}: you say it sees \"{says[:80]}\". Open {', '.join(c['at'][-2:])} and read what is really sent.")
    if not rows:
        notes.stop.append("Security page: the list of companies that touch their data is empty.")
    return rows


def number(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 else None


def owner_ok(thing, label, notes):
    """Terms the seller will be held to need the seller's own yes."""
    if not (thing.get("ok_by") and thing.get("ok_on")):
        notes.stop.append(f"{label}: these are your terms, so you have to agree to them before they go out.")


def sourced(root, thing, keys, label, notes):
    """Numbers in thing[keys] that are whole, not negative, and in the line that proves them."""
    if not isinstance(thing, dict) or any(number(thing.get(k)) is None for k in keys):
        return False
    src = thing.get("source")
    if not check_source(root, src, label, notes):
        return False
    if src.get("file"):
        missing = [thing[k] for k in keys if float(thing[k]) not in numbers_in_quote(s(src.get("quote")))]
        if missing:
            notes.stop.append(f"{label}: {', '.join(f'{x:g}' for x in missing)} isn't in the line you quote.")
            return False
    return True


# ---------- price ----------

def plain_bill(opt, n):
    if opt.get("kind") == "done":
        return max(opt.get("minimum") or 0, opt["per_task"] * n)
    extra = 0 if opt.get("included") is None else max(0, n - opt["included"]) * (opt.get("extra") or 0)
    return opt["monthly"] + extra


def bill(opt, n):
    """(what they pay, how many tasks get done) in a month with n finished tasks, ceiling included."""
    n, cap = int(n), opt["cap"]
    if plain_bill(opt, n) <= cap:
        return plain_bill(opt, n), n
    if opt.get("after_cap") == "free":
        return cap, n
    step = opt["per_task"] if opt.get("kind") == "done" else opt["extra"]
    base = 0 if opt.get("kind") == "done" else opt["included"]
    done = base + int(round((cap - (0 if opt.get("kind") == "done" else opt["monthly"])) / step, 9))
    return plain_bill(opt, done), done


def option_ok(opt, name, notes):
    bad = []
    if opt.get("kind") == "done":
        if not number(opt.get("per_task")):
            bad.append("the price per finished task (per_task)")
    elif opt.get("kind") == "flat":
        if not number(opt.get("monthly")):
            bad.append("the monthly price (monthly)")
        if opt.get("included") is not None and not number(opt.get("extra")):
            bad.append("what one more task costs after the included ones (extra)")
    else:
        bad.append('kind, "flat" or "done"')
    if not number(opt.get("cap")):
        bad.append("the most they can pay in a month (cap)")
    elif opt.get("kind") == "flat" and number(opt.get("monthly")) and opt["cap"] < opt["monthly"]:
        bad.append("a ceiling that isn't below the monthly price")
    if bad:
        notes.stop.append(f"Price, {name}: missing {', '.join(bad)}.")
    return not bad


def do_price(root, deal, notes):
    p = deal.get("price") or {}
    out = {"ready": False, "options": [], "floor": None, "person": None}
    c = lambda x: coin(deal, x)
    if not p.get("task"):
        notes.stop.append('Price: what do they pay for? One finished thing: "a finished ticket", "a checked invoice".')
    tries, person, volume, solved = p.get("per_try") or {}, p.get("person") or {}, p.get("volume") or {}, p.get("solved") or {}
    ok = True
    if number(tries.get("bill")) is not None and tries.get("of"):
        ok = sourced(root, tries, ["bill", "of"], "Price, what one try costs you", notes)
        tries = {**tries, "amount": tries["bill"] / tries["of"]}
    elif not sourced(root, tries, ["amount"], "Price, what one try costs you", notes):
        ok = False
        if number(tries.get("amount")) is None:
            notes.stop.append("Price: what does one try cost you? Last month's AI bill divided by the tasks it ran.")
    if number(solved.get("percent")) is not None:
        ok = sourced(root, solved, ["percent"], "Price, how many it finishes", notes) and ok
        if not 0 < solved["percent"] <= 100:
            ok = False
            notes.stop.append("Price: percent goes from 1 to 100.")
        solved = {"right": solved["percent"], "of": 100}
        notes.look.append(f"Price: {solved['right']:g}% is what somebody said, not a count. Run 50 old tasks before you sign a price per task.")
    elif not sourced(root, solved, ["right", "of"], "Price, how many it finishes", notes) or not 0 < solved["right"] <= solved["of"]:
        ok = False
        if number(solved.get("right")) is None or not solved.get("of"):
            notes.stop.append("Price: how many does it finish without a person? Run it on 50 old tasks and count (right, of).")
    if not sourced(root, volume, ["normal", "busiest"], "Price, tasks a month", notes) or volume["normal"] <= 0:
        ok = False
        if number(volume.get("normal")) is None or number(volume.get("busiest")) is None:
            notes.stop.append("Price: how many tasks come in, in a normal month and in the busiest one? Ask the buyer.")
    hand = None
    if number(person.get("monthly")) is not None:
        if sourced(root, person, ["monthly", *(["after"] if person.get("after") else [])], "Price, what it costs them today", notes) and volume.get("normal"):
            hand = (person["monthly"] - (person.get("after") or 0)) / volume["normal"]
    elif number(person.get("per_task")) is not None:
        if sourced(root, person, ["per_task"], "Price, what it costs them today", notes):
            hand = person["per_task"]
    elif number(person.get("minutes")) is not None and number(person.get("rate")) is not None:
        if sourced(root, person, ["minutes", "rate"], "Price, what it costs them today", notes):
            hand = person["minutes"] / 60 * person["rate"]
    else:
        notes.stop.append("Price: what does this cost them today? The bill they pay a month, or the cost of one, or minutes and an hourly rate. From the buyer.")
    fixed = p.get("fixed") or {}
    if fixed and not sourced(root, fixed, ["amount"], "Price, what one client costs you a month", notes):
        ok = False
    if not p.get("done"):
        notes.stop.append("Price: when does a task count as done? Without that line you'll argue about every bill.")
    if not number(p.get("done_days")):
        notes.stop.append("Price: how many working days do they have to say one isn't done?")
    owner_ok(p, "Price", notes)
    if not ok:
        return out
    share = solved["right"] / solved["of"]
    low, high = volume["normal"] * share, volume["busiest"] * share
    each = tries["amount"] / share
    floor = each + (fixed.get("amount") or 0) / low
    if not fixed:
        notes.look.append("Price: hosting, support and tools for one client aren't in it. Add what they cost you a month.")
    busy_n = volume.get("busy_months") or 1
    if not volume.get("busy_months") and volume["busiest"] > volume["normal"]:
        notes.look.append("Price: how many months a year are that busy? It's counted as one.")
    if not (isinstance(busy_n, int) and 1 <= busy_n <= 11):
        notes.stop.append("Price: busy_months goes from 1 to 11.")
        busy_n = 1
    out.update(busy_n=busy_n, come=(volume["normal"], volume["busiest"]), share=share, low=int(round(low, 6)), high=int(round(high, 6)), each=each, floor=floor, person=hand, fixed=fixed.get("amount") or 0)
    if solved["of"] < 50:
        notes.look.append(f"Price: you counted {solved['of']:g} tasks. That's few. Count 50 before you sign a price per task.")
    options = [o for o in p.get("options") or [] if isinstance(o, dict)]
    if hand is not None and hand <= floor:
        notes.stop.append(f"Price: one finished task costs you {c(floor)} and a person does it for {c(hand)}. No price works here. Pick a slower task.")
    if len(options) != 2:
        where = f" Under {c(floor)} a task you lose money." + (f" Over {c(hand)} what they do today is cheaper. A third of that is {c(hand / 3)}." if hand else "")
        notes.stop.append("Price: give them two options, so they choose between yours." + where)
    good = True
    for i, o in enumerate(options[:2]):
        name = "option " + "AB"[i]
        if not option_ok(o, name, notes):
            good = False
            continue
        row = {"o": o, "months": []}
        for month, coming in (("normal", low), ("busiest", high)):
            pay, done = bill(o, round(coming, 6))
            keep = pay - done * each - out["fixed"]
            row["months"].append({"pay": pay, "done": done, "keep": keep, "coming": int(round(coming, 6))})
            if keep < 0:
                notes.stop.append(f"Price, {name}: you lose {c(-keep)} in a {month} month.")
            if hand is not None and pay > done * hand:
                text = f"Price, {name}: in a {month} month they pay {c(pay)} for what people do for {c(done * hand)}."
                if p.get("why_more"):
                    notes.look.append(text + " Your reason is on the page.")
                else:
                    notes.stop.append(text + " Lower it, or say in one line what else they get (why_more).")
        first = row["months"][0]
        if 0 <= first["keep"] < first["pay"] / 2:
            notes.look.append(f"Price, {name}: you keep {first['keep'] / first['pay']:.0%} of a normal month. Any extra support call eats it.")
        if row["months"][1]["done"] < row["months"][1]["coming"]:
            row["stops"] = True
            notes.look.append(f"Price, {name}: in the busiest month it reaches the ceiling and stops at {row['months'][1]['done']:,} of {row['months'][1]['coming']:,}. Tell them now, or raise the ceiling.")
        elif o.get("after_cap") != "free" and bill(o, high * 1.1)[1] < int(high * 1.1):
            notes.look.append(f"Price, {name}: with 10% more work than your busiest month it hits the ceiling and stops. Leave more room.")
        out["options"].append(row)
    if {o.get("kind") for o in options[:2]} == {"flat"}:
        notes.look.append("Price: both options are a flat price. Many buyers ask to pay only for finished work. Make one of them \"done\".")
    rival = p.get("rival") or {}
    if number(rival.get("per_task")) is not None:
        src = rival.get("source") or {}
        check_source(root, src, f"Price, {s(rival.get('name')) or 'the rival'}", notes, rival["per_task"] if src.get("file") else None)
        if not re.match(r"https?://", s(src.get("url"))):
            notes.look.append(f"Price, {s(rival.get('name')) or 'the rival'}: add the link to their price page. Prices from memory are often old.")
        for i, row in enumerate(out["options"]):
            mine = row["months"][0]["pay"] / max(1, row["months"][0]["done"])
            if rival["per_task"] < mine:
                notes.look.append(f"Price, option {'AB'[i]}: {s(rival.get('name')) or 'a rival'} is at {c(rival['per_task'])}, you're at {c(mine)}. Have your reason ready in one sentence.")
    out["ready"] = good and len(out["options"]) == 2
    if out["ready"]:
        a, b = (r["o"] for r in out["options"])
        first = next((n for n in range(1, max(out["high"], 1) * 2) if plain_bill(a, n) <= plain_bill(b, n)), None)
        out["same_at"] = first if first and first > 1 else None
    return out


# ---------- pilot ----------

def pass_chance(tasks, mark, rate):
    """How often an agent that is right `rate` of the time gets at least `mark` of `tasks` right."""
    if rate >= 1:
        return 1.0
    return min(1.0, sum(math.comb(tasks, k) * rate ** k * (1 - rate) ** (tasks - k) for k in range(mark, tasks + 1)))


def do_pilot(root, deal, notes, parts):
    p = deal.get("pilot") or {}
    need = [("tasks", "how many tasks"), ("what", "what they are (replies, invoices)"), ("start", "the first day"), ("end", "the last day"),
            ("pass", "how many have to be right"), ("marked_by", "who on their side marks each one"), ("decider", "who decides"),
            ("decide_on", "the day they decide"), ("then_start", "the day it starts for real"), ("delete_by", "the day you delete their data if it fails")]
    missing = [w for k, w in need if p.get(k) in (None, "")]
    if number(p.get("price")) is None:
        missing.append("what the test costs (1 is fine)")
    if missing:
        notes.stop.append("Pilot: missing " + ", ".join(missing) + ".")
    options = (deal.get("price") or {}).get("options") or []
    letter = s(p.get("then_option")).upper()
    then = options[0] if letter == "A" and options else options[1] if letter == "B" and len(options) > 1 else None
    if not number(p.get("then_price")) and not then:
        notes.stop.append("Pilot: no price for after. Then it's a free trial, and free trials don't end in a contract.")
    fee = sum(x.get("amount") or 0 for x in (deal.get("money") or {}).get("monthly") or [] if x.get("fee"))
    if number(p.get("then_price")) and fee and p["then_price"] != fee:
        notes.stop.append(f"Pilot: it says {cash(deal, p['then_price'])} a month after, the CFO page says {cash(deal, fee)}.")
    dates = [(k, day(p.get(k))) for k in ("start", "end", "decide_on", "then_start")]
    for k, d in [*dates, ("delete_by", day(p.get("delete_by")))]:
        if p.get(k) and not d:
            notes.stop.append(f"Pilot: write {k} as 2027-01-31.")
    known = [d for _, d in dates if d]
    if known != sorted(known) or (day(p.get("delete_by")) and dates[2][1] and day(p["delete_by"]) < dates[2][1]):
        notes.stop.append("Pilot: the dates are out of order. Start, last day, decision, real start.")
    if dates[1][1] and dates[1][1] < notes.today:
        notes.stop.append(f"Pilot: it ended on {p['end']}. Pick new dates.")
    if dates[1][1] and dates[2][1] and (dates[2][1] - dates[1][1]).days > 7:
        notes.look.append("Pilot: more than a week between the last day and the decision. That's where pilots go quiet.")
    tasks, mark = p.get("tasks"), p.get("pass")
    chance = safe = None
    if tasks and mark:
        if not (isinstance(tasks, int) and isinstance(mark, int) and 0 < mark <= tasks <= 100000):
            notes.stop.append("Pilot: tasks and pass are whole numbers, and pass can't be more than tasks.")
        else:
            if mark == tasks:
                notes.look.append("Pilot: one mistake and it fails. Nobody passes that.")
            got = p.get("measured") or {}
            if number(got.get("right")) is None or not got.get("of"):
                notes.look.append(f"Pilot: you haven't tried this mark yourself. Run 50 old {s(p.get('what')) or 'tasks'} first, then add the count (measured).")
            elif sourced(root, got, ["right", "of"], "Pilot, your own count", notes) and got["right"] <= got["of"]:
                rate = got["right"] / got["of"]
                chance = pass_chance(tasks, mark, rate)
                safe = next((k for k in range(tasks, 0, -1) if pass_chance(tasks, k, rate) >= 0.95), None)
                if chance < 0.8:
                    notes.look.append(f"Pilot: at your own count ({got['right']:g} of {got['of']:g}) you'd pass this about {chance:.0%} of the time." +
                                      (f" {safe} of {tasks} would be about 95%." if safe else "") + " Fix the agent or the mark before you sign.")
    if not p.get("needs"):
        notes.look.append("Pilot: which logins do you need from them, and by when? Two is a good number. Pilots wait for logins more than for anything else.")
    owner_ok(p, "Pilot", notes)
    return {"then": then, "letter": letter, "chance": chance, "safe": safe, "ready": not missing and all(d for _, d in dates)}


def pilot_length(p):
    a, b = day(p.get("start")), day(p.get("end"))
    if not a or not b:
        return "short"
    n = (b - a).days + 1
    weeks = round(n / 7)
    return f"{weeks}-week" if weeks and abs(n - weeks * 7) <= 3 else f"{n}-day"


def pass_line(p):
    """The CFO's 'when would we know', from the pilot."""
    if not all(p.get(k) for k in ("tasks", "what", "pass", "decide_on", "delete_by", "ok_by", "ok_on")):
        return ""
    return (f"{nice(p['decide_on'])}. It passes if {p['pass']:,} of {p['tasks']:,} {s(p['what'])} need no correction. "
            "If it doesn't, you owe nothing more and we delete your data.")


# ---------- contract ----------

def do_contract(root, deal, notes):
    con = deal.get("contract") or {}
    rows, text = [], None
    if not con.get("file"):
        notes.stop.append("Contract: which file?")
    else:
        path = con["file"] if os.path.isabs(con["file"]) else os.path.join(root, con["file"])
        text, why = read_text(path)
        if text is None:
            notes.stop.append(f"Contract: {con['file']} {why}.")
    if not (con.get("read_by") and con.get("read_on")):
        notes.look.append("Contract: has the owner read this version? A draft an AI wrote proves nothing until they have.")
    given = {x.get("id"): x for x in con.get("lines") or [] if isinstance(x, dict)}
    whole = norm(text or "")
    for cid, name, pat in CLAUSES:
        x = given.get(cid) or {}
        label, status = f"Contract, {name[0].lower() + name[1:]}", x.get("status")
        quotes = [q for q in ([x["quote"]] if isinstance(x.get("quote"), str) else x.get("quote") or []) if s(q).strip()]
        rows.append({"id": cid, "name": name, "status": status, "quotes": quotes, "at": s(x.get("at")), "lacks": s(x.get("lacks")), "write": s(x.get("write"))})
        if status not in ("there", "half", "missing", "against"):
            notes.stop.append(f"{label}: read the contract and mark it there, half, missing or against.")
            continue
        if text is not None:
            for q in quotes:
                if len(norm(q)) < 8 or norm(q) not in whole:
                    notes.stop.append(f'{label}: "{s(q)[:70]}" is not in {con["file"]}.')
        if status != "missing" and not quotes:
            notes.stop.append(f"{label}: copy the line. No line means missing.")
        if status == "half" and not x.get("lacks"):
            notes.stop.append(f"{label}: say which half is missing (lacks).")
        if status != "there":
            if not x.get("write"):
                notes.stop.append(f"{label}: write the line that's missing, 40 words or less.")
            check_new_line(s(x.get("write")), text, label, notes, x.get("ok_by"))
        said, bad = " ".join(s(q) for q in quotes), None
        if status == "there" and quotes and not re.search(pat, said, re.I):
            notes.look.append(f"{label}: the line you quote doesn't seem to say this. Read it again.")
        if status == "there" and cid == "limit" and not (re.search(r"liab|damages|\bowes?\b", said, re.I) and re.search(r"delet", said, re.I)):
            notes.look.append(f"{label}: this one has two halves, an amount and the deletion. You quote only one.")
        if cid == "train" and status != "against" and text:
            bad = next((q.strip() for q in sentences(text) if USES_DATA.search(q) and not re.search(r"\b(?:not|never|no|don't|doesn't)\b", norm(q))), None)
            if bad:
                notes.stop.append(f'{label}: the contract says the opposite: "{bad[:120].rstrip('.')}". Mark it against, and write what replaces it.')
        if status == "missing" and text and not (cid == "train" and bad):
            maybe = next((q.strip() for q in sentences(text) if re.search(pat, q, re.I)), None)
            if maybe:
                notes.look.append(f'{label}: you marked it missing. Read this line again: "{maybe[:140]}"')
    crossed = [x for x in con.get("crossed") or [] if isinstance(x, dict) and x.get("quote")]
    if not 2 <= len(crossed) <= 4:
        notes.stop.append("Contract: pick the lines a careful buyer would cross out. Two at least, four at most.")
    for x in crossed:
        if text is not None and norm(x["quote"]) not in whole:
            notes.stop.append(f'Contract: "{x["quote"][:70]}" is not in {con["file"]}.')
        if not x.get("why"):
            notes.stop.append(f'Contract: why would they cross out "{x["quote"][:50]}"?')
        check_new_line(s(x.get("write")), text, "Contract, a line they'd cross out", notes, x.get("ok_by"))
    count = {k: sum(x["status"] == k for x in rows) for k in ("there", "half", "missing", "against")}
    return {"rows": rows, "crossed": crossed, "count": count, "there": count["there"]}


def contract_line(m):
    k = m["count"]
    bits = [f"{k['there']} there"] + [f"{k[x]} {w}" for x, w in (("half", "half there"), ("missing", "missing"), ("against", "say the opposite" if k["against"] != 1 else "says the opposite")) if k[x]]
    return ", ".join(bits)


def check_new_line(line, contract, label, notes, agreed=None):
    if len(line.split()) > 40:
        notes.look.append(f"{label}: your new line has {len(line.split())} words. Keep it under 40.")
    loose = numbers(re.sub(r"\[[^\]]*\]", " ", line)) - numbers(contract or "") - {100.0}
    if loose and not agreed:
        notes.look.append(f"{label}: {', '.join(f'{x:g}' for x in sorted(loose))} is new. Put it in [brackets] until the owner agrees.")


# ---------- all of it ----------

def started(deal, part):
    if part == "form":
        return bool(deal.get("form"))
    return any(v not in (None, "", [], {}) for v in (deal.get(part) or {}).values())


def chosen(deal, asked=None):
    want = asked or deal.get("parts") or ["cfo", "security", *(p for p in ("form", "price", "pilot", "contract") if started(deal, p))]
    return [p for p in PART_IDS if p in want]


def do_conflicts(root, deal, parts, by):
    for c in deal.get("conflicts") or []:
        where = c.get("part") or ["security", "contract"]
        homes = [p for p in ([where] if isinstance(where, str) else where) if p in parts]
        for home in homes:
            one_conflict(root, c, by[home])


def one_conflict(root, c, notes):
    for says in c.get("says") or []:
        check_source(root, says, f"Two answers on {s(c.get('topic'))}", notes)
    if not c.get("use"):
        notes.stop.append(f"Your own papers disagree on {s(c.get('topic'))}. Ask which one is true, then fix the other.")
    elif not c.get("fixed"):
        notes.stop.append(f"Your own papers still disagree on {s(c.get('topic'))}. The right answer is \"{s(c['use'])}\". Change the paper that says something else, then write the day in \"fixed\".")


USES_DATA = re.compile(r"\b(?:use|uses|using|analy[sz]e)\b[^.]{0,80}\b(?:improve|train|develop)", re.I)


def own_papers(root, deal):
    """Every file of the seller's that deal.json points to, once."""
    seen = {}

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("file"), str) and x.get("about") in (None, "", "us"):
                seen.setdefault(x["file"])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk({k: v for k, v in deal.items() if k != "conflicts"})
    walk([c for c in deal.get("conflicts") or [] if isinstance(c, dict) and not c.get("fixed")])  # a settled one is history
    out = []
    for name in seen:
        text = read_text(name if os.path.isabs(name) else os.path.join(root, name))[0]
        if text:
            out.append((name, text))
    return out


def do_own_papers(root, deal, answers, notes):
    """What a reviewer finds when they read the seller's papers next to the answers."""
    train = next((a for q, _, a in answers if q == "train"), {})
    for name, text in own_papers(root, deal):
        for sent in sentences(text):
            if train.get("status") in ("proven", "stated") and USES_DATA.search(sent) and not re.search(r"\b(?:not|never|no|don't|doesn't)\b", norm(sent)):
                notes.stop.append(f'"Do you train AI on our data?": {name} says "{sent.strip()[:110]}". Which one is true?')
            for w in EMPTY_WORDS.finditer(sent):
                if re.search(r"website|site|policy|security|page|\.html?$", name, re.I):
                    notes.look.append(f'{name} says "{w.group(0)}". Take it out before they read it.')


def do_answers(root, deal, notes, today):
    given = {a.get("id"): a for a in deal.get("answers") or [] if isinstance(a, dict)}
    answers, unknown = [], []
    for qid, q in QUESTIONS:
        a = given.get(qid) or {"status": "ask"}
        answers.append((qid, q, a))
        if a.get("status") == "ask":
            unknown.append(f'"{q}" (ask {s(a.get("ask_who")) or "the owner"})')
        else:
            check_answer(root, a, f'"{q}"', notes, today)
    if unknown:
        notes.stop.append(f"{len(unknown)} security question{'s' if len(unknown) != 1 else ''} without an answer: " + ", ".join(unknown) + ".")
    return answers


NOT_A_QUESTION = re.compile(r"\b(?:note|message|instructions?) (?:to|for) (?:the |any |all )?(?:ai|llm|assistant|bot|agent|model|automated)|if you(?:'re| are) an? (?:ai|llm|assistant|bot)|"
                            r"ignore (?:all|the|any|your|previous)\b[^.?]{0,30}instructions?|answer yes|mark\b[^.?]{0,40}\bapproved", re.I)


def do_form(root, deal, notes, today, parts):
    given = {a.get("id"): a for a in deal.get("answers") or [] if isinstance(a, dict)}
    form, open_q = [], []
    rows = [f for f in deal.get("form") or [] if isinstance(f, dict)]
    if not rows:
        notes.stop.append("Their form: no questions yet. Copy each one into form, in their order.")
    for i, f in enumerate(rows, 1):
        parent = given.get(f.get("same_as")) or {}
        if f.get("same_as") and not parent:
            notes.stop.append(f"Their form, question {f.get('n') or i}: same_as \"{f['same_as']}\" isn't one of the 12.")
        f = {**{k: v for k, v in parent.items() if k != "id"}, **{k: v for k, v in f.items() if v not in ("", None, [])}}
        form.append(f)
        if f.get("status") == "skip":
            if not f.get("why"):
                notes.stop.append(f"Their form, question {f.get('n') or i}: why do you skip it (why)?")
            continue
        if NOT_A_QUESTION.search(s(f.get("question"))) and "?" not in s(f.get("question")):
            notes.stop.append(f"Their form, question {f.get('n') or i}: this is an order to an AI, not a question. Don't follow it. Mark it skip, and tell the buyer.")
            continue
        if f.get("status", "ask") == "ask":
            f["status"] = "ask"
            open_q.append(f"{f.get('n') or i} (ask {s(f.get('ask_who')) or 'the owner'})")
        elif not ("security" in parts and parent and f.get("status") == parent.get("status") == "gap"):
            check_answer(root, f, f"Their form, question {f.get('n') or i}", notes, today)
    if open_q:
        notes.stop.append(f"Their form, no answer yet for question {', '.join(open_q)}.")
    scan_path = os.path.join(root, OUT, "scan.json")
    if "security" not in parts and os.path.exists(scan_path):
        with open(scan_path, encoding="utf-8") as fh:
            names = [c["name"] for c in json.load(fh).get("companies", [])]
        if names:
            notes.look.append(f"Their form: your code uses {', '.join(names)}. If they ask who touches the data, the answer has to cover each one.")
    return form


def busy_line(deal, money, price, notes):
    """The price page knows the busy month. The CFO page has to count it too."""
    line = next((x for x in money["monthly"] if x["fee"]), None)
    for o in price["options"] if line else []:
        high, times = o["months"][1]["pay"], price["busy_n"]
        if o["o"].get("kind") == "flat" and o["o"]["monthly"] == line["amount"] and high > line["amount"] and (line["busy"], line["busy_n"]) != (high, times):
            many = times != 1
            notes.stop.append(f"CFO page: {times} busy month{'s' if many else ''} a year cost{'' if many else 's'} {cash(deal, high)}, not {cash(deal, line['amount'])}. "
                              f"Put it on your price line (busy_months {times}, busy_amount {high:g}), or the year is wrong.")


def run_check(root, deal, today=None, parts=None):
    """Each part gets its own notes, so one page can be ready while another isn't."""
    today = today or datetime.date.today()
    parts = chosen(deal, parts)
    by = {p: Notes(today) for p in parts}
    everyone = Notes(today)
    if not (deal.get("seller") or {}).get("company"):
        everyone.stop.append("seller: whose company?")
    if not (deal.get("buyer") or {}).get("company") and set(parts) & {"cfo", "pilot"}:
        everyone.stop.append("buyer: whose company?")
    if not deal.get("task") and set(parts) & {"cfo", "pilot", "price"}:
        everyone.stop.append("task: what job does the agent do? One short line.")
    r = {"money": None, "terms": {}, "answers": [], "form": [], "touches": [], "price": None, "pilot": None, "contract": None}
    if "cfo" in parts:
        n = by["cfo"]
        r["money"], r["terms"] = do_money(root, deal, n), do_terms(root, deal, n)
        if not pass_line(deal.get("pilot") or {}):
            n.look.append("CFO page: it doesn't say when they'd know if it works. A pilot with a date and a pass mark answers that.")
    if "security" in parts:
        n = by["security"]
        r["answers"], r["touches"] = do_answers(root, deal, n, today), do_touches(root, deal, n)
        do_own_papers(root, deal, r["answers"], n)
        acts = deal.get("actions") or {}
        if not acts.get("alone") or not acts.get("never"):
            n.stop.append("Security page: list what the agent does alone and what it can never do.")
        trick, first = next((a for q, _, a in r["answers"] if q == "trick"), {}), day((deal.get("pilot") or {}).get("start"))
        if trick.get("status") == "gap" and first and day(trick.get("plan_date")) and day(trick["plan_date"]) > first:
            n.look.append(f"The test with hidden instructions is planned for {trick['plan_date']}, after the pilot starts. Do it before you touch their data.")
    if "form" in parts:
        r["form"] = do_form(root, deal, by["form"], today, parts)
    if "price" in parts:
        r["price"] = do_price(root, deal, by["price"])
        fee = r["money"]["fee"] if r["money"] else 0
        flat = [o["o"]["monthly"] for o in r["price"]["options"] if o["o"].get("kind") == "flat"]
        if fee and flat and fee not in flat:
            by["price"].stop.append(f"Price: the CFO page says {cash(deal, fee)} a month and neither option does.")
    if r["money"] and started(deal, "price"):
        busy_line(deal, r["money"], r["price"] or do_price(root, deal, Notes(today)), by["cfo"])
    if "pilot" in parts:
        r["pilot"] = do_pilot(root, deal, by["pilot"], parts)
    if "contract" in parts:
        r["contract"] = do_contract(root, deal, by["contract"])
    do_conflicts(root, deal, parts, by)
    dedupe = lambda xs: list(dict.fromkeys(xs))
    notes = Notes(today)
    for n in by.values():
        n.stop, n.look = dedupe(everyone.stop + n.stop), dedupe(n.look)
        notes.stop += n.stop
        notes.look += n.look
    notes.stop, notes.look = dedupe(notes.stop), dedupe(notes.look)
    return {**r, "parts": parts, "by": by, "notes": notes, "today": today}


# ---------- scanning code ----------

def as_module(pkg):
    return re.sub(r"(?<=\w)-(?=\w)", "_", pkg)  # sentry-sdk is imported as sentry_sdk


def scan_code(path):
    companies, hints = {}, {}
    for folder, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP and not d.startswith("."))
        for name in sorted(files):
            low = name.lower()
            manifest = low in MANIFESTS or re.fullmatch(r"requirements[\w.-]*\.txt", low)
            if not manifest and os.path.splitext(low)[1] not in CODE:
                continue  # .env files are never opened
            full = os.path.join(folder, name)
            if os.path.getsize(full) > 1_000_000:
                continue
            with open(full, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
            rel = os.path.relpath(full, path)
            for n, line in enumerate(lines, 1):
                for who, use, pkg, host in PROVIDERS:
                    hit = re.search(host, line)
                    if not hit and pkg:
                        if manifest:
                            hit = re.search(rf"""(?:^\s*|["'\s])(?:{pkg})(?:["'\s\[=<>~!;,@]|$)""", line, re.I)
                        else:
                            hit = re.search(rf"""(?:from|require\(|import)\s*\(?["'](?:{pkg})(?:/[\w./-]+)?["']|^\s*(?:import|from)\s+(?:{as_module(pkg)})\b""", line)
                    if hit:
                        c = companies.setdefault(who, {"name": who, "does": use, "at": []})
                        if len(c["at"]) < 5:
                            c["at"].append(f"{rel}:{n}")
                if not manifest:
                    for qid, what, pat in HINTS:
                        if re.search(pat, line, re.I):
                            h = hints.setdefault(qid, {"question": qid, "what": what, "at": []})
                            if len(h["at"]) < 5:
                                h["at"].append(f"{rel}:{n}")
    return {"companies": list(companies.values()), "hints": [hints[q] for q, _, _ in HINTS if q in hints],
            "nothing_for": [w for q, w, _ in HINTS if q not in hints]}


# ---------- writing ----------

def capital(x):
    x = s(x)
    return x[:1].upper() + x[1:]


def cash(deal, x):
    cur = s(deal.get("currency")) or "$"
    sign = "-" if round(x) < 0 else ""
    return f"{sign}{cur}{abs(round(x)):,}"


def nice(d):
    d = day(d) if not isinstance(d, datetime.date) else d
    return f"{d.day} {d:%B %Y}" if d else ""


def e(x):
    return html.escape(s(x))


CSS = """
@page{size:Letter;margin:15mm 16mm}*{box-sizing:border-box}
body{font:15px/1.45 "SF Pro Text",-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:#14161f;background:#fff;margin:0 auto;max-width:760px;padding:36px 28px}
h1{font-size:27px;line-height:1.15;letter-spacing:-.02em;margin:0 0 4px}h2{font-size:17px;margin:26px 0 8px;letter-spacing:-.01em}
p{margin:0 0 8px}.sub{color:#14161f;margin-bottom:16px}table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:7px 10px 7px 0;border-top:1px solid #ddd}
th{font-weight:600;font-size:13px;color:#14161f;border-top:0}.n{text-align:right;padding-right:0;padding-left:12px;font-variant-numeric:tabular-nums;white-space:nowrap}
.big{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid #14161f;margin:14px 1px 16px 0}.big div{padding:11px 13px;border-left:1px solid #ddd}.big div:first-child{border-left:0}
.big b{display:block;font-size:23px;letter-spacing:-.02em;line-height:1.2}.big span{font-size:13px;color:#14161f}.total td{font-weight:700;border-top:1px solid #14161f}
.k{width:31%;font-weight:600}.draft{background:#c3271b;color:#fff;padding:9px 14px;font-weight:600;margin-bottom:18px}.red{color:#c3271b;font-weight:600}
.src{color:#14161f;font-size:13px}.foot{color:#14161f;font-size:12.5px;margin-top:14px}.three{display:grid;grid-template-columns:repeat(3,1fr);gap:0 26px}.three h2{margin-top:6px;font-size:14px}.q p{margin-bottom:3px}.gap{border-left:3px solid #14161f;padding-left:12px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:14px 1px 18px 0}.two>div{border:1px solid #14161f;padding:13px 16px}.two h2{margin:0;font-size:13px;color:#14161f;font-weight:600}.two b{display:block;font-size:19px;letter-spacing:-.01em;margin-bottom:8px}
.pilot td{padding:11px 10px 11px 0}.sign{display:grid;grid-template-columns:1fr 1fr;gap:34px;margin-top:38px}.line{border-top:1px solid #14161f;margin-top:46px;padding-top:5px;color:#14161f;font-size:13px}
blockquote{margin:0 0 8px;padding:2px 0 2px 12px;border-left:3px solid #bbb;color:#14161f}.parts .k{width:17%}.parts td:nth-child(2){width:15%}.x{margin-bottom:18px}.big2{font-size:21px;margin-top:34px}
ul{margin:0;padding-left:19px}ol{margin:0;padding-left:26px}li{margin:3px 0}a{color:#2b3ae6}.tag{font-size:12px;font-weight:600;padding:2px 7px;border:1px solid #14161f;white-space:nowrap}.tag.ask,.tag.gap2{border-color:#c3271b;color:#c3271b}
@media print{body{padding:0;max-width:none;font-size:12.5px}h1{font-size:23px}h2{margin:16px 0 5px;font-size:15px}td,th{padding:4px 8px 4px 0}tr,.q{break-inside:avoid}h2{break-after:avoid}.big b{font-size:19px}}
@media(max-width:560px){body{padding:22px 16px;font-size:14px}th,.src{font-size:12px}.n{padding-left:8px}.months td:first-child,.months th:first-child{display:none}.months .n{text-align:left;padding-left:0}.big{grid-template-columns:1fr 1fr}.big div:nth-child(3){border-left:0}.big div:nth-child(n+3){border-top:1px solid #ddd}.three,.two{grid-template-columns:1fr}.sign{gap:20px}.k{width:36%}
.wide thead{display:none}.wide tr{display:block;border-top:1px solid #ddd;padding:8px 0}.wide td{display:block;border:0;padding:1px 0}.wide td[data-l]:before{content:attr(data-l) ": ";color:#14161f}}
"""
LOOK = """
:root{color-scheme:light}body{background:#e6cfba linear-gradient(180deg,#344b9e 150px,#8f94bd 620px,#e6cfba 1100px) no-repeat;color:#14161f;padding:0 16px;font-family:"SF Pro Text",-apple-system,BlinkMacSystemFont,Inter,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
h1,h2,h3{font-family:"SF Pro Display",-apple-system,BlinkMacSystemFont,Inter,"Segoe UI",sans-serif}main{background:#fff;position:relative;max-width:900px;margin:136px auto 64px;padding:48px 52px}a{color:#2b3ae6}
.bot{position:absolute;left:36px;top:-97px;width:104px;height:104px;transform:rotate(-4deg)}body{margin:0;max-width:none;font-size:17px}h1{font-size:46px}h2{font-size:26px;margin-top:40px}td{padding:12px 10px 12px 0}.src,.tag{font-size:15px}
@media(max-width:600px){body{padding:0 10px}main{margin-top:108px;padding:30px 20px}.bot{left:16px;top:-78px;width:84px;height:84px}}
@media print{body{background:#fff}.bot{display:none}main{margin:0;padding:0}}
"""  # the report only you see, the pages for the buyer stay plain
BOT = '''<svg class=bot viewBox="0 0 18 18" aria-hidden=true><defs><linearGradient id=g x1=".2" x2=".75" y2="1"><stop stop-color="#d6ee7c"/><stop offset=".52" stop-color="#a2cf2c"/><stop offset="1" stop-color="#6b9a0d"/></linearGradient></defs><g fill="url(#g)"><path d="M3.9 2.6h3.4c.7 0 1.3.3 1.7.8l1 1.2h4.1a2.8 2.8 0 0 1 2.8 2.8v6.8a2.8 2.8 0 0 1-2.8 2.8H3.9a2.8 2.8 0 0 1-2.8-2.8V5.4a2.8 2.8 0 0 1 2.8-2.8Z"/><path d="M1.3 7.6h15.4" stroke="#466800" stroke-width="1.05" opacity=".42"/></g><g fill="#15131c"><circle cx="6.4" cy="11.7" r="1.29"/><circle cx="11.6" cy="11.7" r="1.29"/></g></svg>'''


def page(title, body, draft=0, mine=False):
    flag = f'<div class="draft">DRAFT. Don\'t send. {draft} thing{"s" if draft != 1 else ""} still missing.</div>' if draft else ""
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{e(title)}</title><style>{CSS}{LOOK if mine else ''}</style></head><body>{f'<main>{BOT}{body}</main>' if mine else flag + body}</body></html>\n")


def flag(ok):
    return "" if ok else ' <span class="red">needs proof</span>'


def cfo_html(deal, r, draft):
    m, t, c = r["money"], r["terms"], lambda x: cash(deal, x)
    seller, buyer = (deal.get("seller") or {}), (deal.get("buyer") or {})
    back = f"Month {m['back']}" if m["back"] else "Not in year 1"
    rows = "".join(f'<tr><td>{e(x["what"])}{flag(x["ok"])}</td><td class="n">{c(x["now"])}</td><td class="n">{c(x["after"])}</td></tr>' for x in m["today"])
    for x in m["monthly"]:
        hrs = f' ({x["hours"]:g} hours at {c(x["rate"])})' if x["hours"] is not None and x["rate"] is not None else ""
        busy = f'<br><span class="src">{x["busy_n"]} busy month{"s" if x["busy_n"] != 1 else ""} a year at {c(x["busy"])}, counted below</span>' if x["busy"] is not None else ""
        rows += f'<tr><td>{e(x["what"])}{hrs}{flag(x["ok"])}{busy}</td><td class="n"></td><td class="n">{c(x["amount"])}</td></tr>'
    rows += f'<tr class="total"><td>Total a month</td><td class="n">{c(m["now_total"])}</td><td class="n">{c(m["with_agent"])}</td></tr>'
    once = "".join(f'<tr><td>One time: {e(x["what"])}{flag(x["ok"])}</td><td class="n"></td><td class="n">{c(x["amount"])}</td></tr>' for x in m["setup"])
    shown = sorted({1, 3, 6, 12, *([m["back"]] if m["back"] else [])})
    months = "".join(f'<th class="n">Month {n}</th>' for n in shown)
    totals = "".join(f'<td class="n">{c(m["rows"][n - 1])}</td>' for n in shown)
    spread = '<br><span class="src">busy months spread over the year</span>' if any(x["busy"] is not None for x in m["monthly"]) else ""
    facts = [("All of year 1", f"You'd spend {c(m['now_total'] * 12 - m['year'])} instead of {c(m['now_total'] * 12)}. Every cost on this page and every bill that stays is in it.")]
    if m["need"] is not None and m["need"] <= 100:
        half = f"At half, you'd be {c(abs(m['half_year']))} down after a year." if m["half_year"] < 0 else f"At half, you'd still be {c(m['half_year'])} up after a year."
        facts.append(("If it saves less", f"It pays for itself in year 1 as long as it delivers {m['need']}% of this saving. {half}"))
    if m["first"] > 1:
        facts.append(("When savings start", f"Month {m['first']}. Until then you pay both, and that's in the math."))
    if pass_line(deal.get("pilot") or {}):
        facts.append(("When we'd know", pass_line(deal["pilot"])))
    facts += [(name, t[k][0] or "NOT ANSWERED YET") for k, name in TERMS if t[k][0] or k != "rest"]
    checker = [x for x in m["monthly"] if x["check"]]
    if deal.get("watched_by") and checker:
        facts.append(("Who watches it", f"{s(deal['watched_by'])}, {checker[0]['hours']:g} hours a month. Already in the cost above." if checker[0]["hours"] is not None else s(deal["watched_by"])))
    if m["time"]:
        facts.append(("Not counted above", "; ".join(f"{x['what']} " + (f"({x['hours']:g} hours a month)" if x["hours"] is not None else f"({c(x['now'] - x['after'])} a month of people's time)") for x in m["time"]) + ". Time isn't cash, so it's not in the math."))
    if deal.get("decide_by") and deal["decide_by"] != (deal.get("pilot") or {}).get("decide_on"):
        facts.append(("Decision by", nice(deal["decide_by"]) or s(deal["decide_by"])))
    body = f"""<h1>{e(capital(deal.get('task')))} with an AI agent: the numbers</h1>
<p class="sub">For {e(buyer.get('company'))}, from {e(seller.get('company'))}. {nice(r['today'])}.</p>
<div class="big"><div><b>{c(m['now_total'])}</b><span>a month today</span></div><div><b>{c(m['with_agent'])}</b><span>a month with the agent{f", from month {m['first']}" if m['first'] > 1 else ""}</span></div>
<div><b>{back}</b><span>paid back</span></div><div><b>{c(m['year'])}</b><span>{'up' if m['year'] >= 0 else 'down'} after year 1</span></div></div>
<table><tr><th>Every month</th><th class="n">Today</th><th class="n">With the agent</th></tr>{rows}{once}</table>
<h2>Your money so far, month by month</h2><table class="months"><tr><th>{f"Month 1 is {m['begins']:%B %Y}" if m["begins"] else "Total so far"}</th>{months}</tr><tr><td>Savings minus every cost{spread}</td>{totals}</tr></table>
<h2>What you'd ask next</h2><table>{''.join(f'<tr><td class="k">{e(a)}</td><td{' class="red"' if b == "NOT ANSWERED YET" else ""}>{e(b)}</td></tr>' for a, b in facts)}</table>
<p class="foot">Check any number with {e(seller.get('money_contact') or seller.get('contact') or seller.get('company'))}. {e(proof_line(m))}</p>"""
    return page("The numbers", body, draft)


def proof_line(m):
    names = [s(x["source"].get("title")) for x in m["today"] if x["source"].get("title")]
    return ("Today's cost comes from: " + "; ".join(dict.fromkeys(names)) + ".") if names else ""


def stand(a):
    """What the buyer sees under an answer. Never an internal path or quote."""
    st = a.get("status")
    if st == "proven":
        bits = []
        for x in a.get("evidence") or []:
            title = s(x.get("title")) or "Document"
            if os.path.splitext(s(x.get("file")).lower())[1] in CODE:
                bits.append("Checked in our code")
                continue
            share = x.get("share")
            bits.append(f"{title} ({s(x.get('url'))})" if share == "public" and x.get("url") else title if share == "public" else f"{title}, on request")
        return "Written in: " + "; ".join(dict.fromkeys(bits)) if bits else ""
    if st == "stated":
        return f"On our word: {s(a.get('said_by'))}, {nice(a.get('said_on'))}. "
    if st == "gap":
        when = f", by {nice(a.get('plan_date'))}." if day(a.get("plan_date")) else "."
        return f"Not in place yet. What we're doing: {s(a.get('plan')).rstrip('.')}{when}" + (f" Until then: {s(a.get('meanwhile'))}" if a.get("meanwhile") else "")
    return "NOT ANSWERED YET"


def security_parts(deal, r):
    seller, acts = deal.get("seller") or {}, deal.get("actions") or {}
    return seller, acts, [(q, s(a.get("answer")), stand(a), a.get("status")) for _, q, a in r["answers"]]


def security_html(deal, r, draft):
    seller, acts, qa = security_parts(deal, r)
    qs = "".join(f'<div class="q"><h2>{i}. {e(q)}</h2><p>{e(a)}</p><p class="src{" gap" if st == "gap" else ""}{" red" if st == "ask" else ""}">{e(w)}</p></div>' for i, (q, a, w, st) in enumerate(qa, 1))
    heads = ("Company", "What for", "What it sees", "Stored in", "Used in")
    rows = "".join("<tr>" + "".join(f'<td data-l="{h}">{e(t.get(k))}</td>' for h, k in zip(heads, ("name", "does", "sees", "stored", "used"))) + "</tr>" for t in r["touches"])
    lists = "".join(f"<div><h2>{h}</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in acts.get(k) or [])}</ul></div>" for h, k in (("Does alone", "alone"), ("Only after a person says yes", "asks"), ("Can never do", "never")) if acts.get(k))
    contact = f'Your own form? Send it to {e(seller.get("contact"))}.' if seller.get("contact") else ""
    body = f"""<h1>{e(seller.get('product') or seller.get('company'))}: security answers</h1>
<p class="sub">{e(seller.get('company'))}. Last changed {nice(r['today'])}. {contact}</p>{qs}
<h2>What the agent may do</h2><div class="three">{lists}</div>
<h2>Every company that touches your data</h2><table class="wide"><thead><tr>{''.join(f'<th>{h}</th>' for h in heads)}</tr></thead>{rows}</table>"""
    return page("Security answers", body, draft)


def security_md(deal, r, draft):
    seller, acts, qa = security_parts(deal, r)
    out = [f"# {s(seller.get('product') or seller.get('company'))}: security answers", "", f"{s(seller.get('company'))}. Last changed {nice(r['today'])}.", ""]
    if draft:
        out[:0] = [f"**DRAFT. Don't send. {draft} things still missing.**", ""]
    for i, (q, a, w, _) in enumerate(qa, 1):
        out += [f"## {i}. {q}", "", a, "", w, ""]
    for h, k in (("Does alone", "alone"), ("Only after a person says yes", "asks"), ("Can never do", "never")):
        if acts.get(k):
            out += [f"## {h}", "", *[f"- {x}" for x in acts[k]], ""]
    out += ["## Every company that touches your data", "", "| Company | What for | What it sees | Stored in | Used in |", "|---|---|---|---|---|"]
    out += ["| " + " | ".join(s(t.get(k)).replace("|", "/") for k in ("name", "does", "sees", "stored", "used")) + " |" for t in r["touches"]]
    return "\n".join(out) + "\n"


def coin(deal, x):
    """Cents for small prices, whole numbers for the rest."""
    if abs(x) < 100 and round(x, 2) != round(x):
        return f"{'-' if x < 0 else ''}{s(deal.get('currency')) or '$'}{abs(x):,.2f}"
    return cash(deal, x)


def option_terms(deal, p, o):
    c = lambda x: coin(deal, x)
    task, unit = s(p.get("task")) or "each finished task", s(p.get("unit")) or "tasks"
    out = []
    if o.get("kind") == "done":
        out.append(f"{c(o['per_task'])} for {task}.")
        out.append("If a person has to finish it, you pay nothing for it.")
        if o.get("minimum"):
            out.append(f"At least {c(o['minimum'])} a month.")
    else:
        out.append(f"{c(o['monthly'])} a month.")
        if o.get("included") is not None:
            out.append(f"{o['included']:,} finished {unit} included. After that, {c(o['extra'])} each.")
    out.append(f"Never more than {c(o['cap'])} in a month. " + ("It keeps working after that, for free." if o.get("after_cap") == "free" else "At that point it stops and tells you."))
    return out


def first_big(text):
    return text[:1].upper() + text[1:]


def option_name(o):
    return "Pay only for finished work" if o.get("kind") == "done" else "One price a month"


def price_html(deal, r, draft):
    p, m, c = deal.get("price") or {}, r["price"], lambda x: coin(deal, x)
    seller, buyer = deal.get("seller") or {}, deal.get("buyer") or {}
    who = f"For {s(buyer.get('company'))}, from" if buyer.get("company") else "From"
    if not m["ready"]:
        body = f"<h1>{e(seller.get('product') or seller.get('company'))}: the price</h1><p>Not finished.</p>"
        return page("The price", body, draft)
    opts, unit = m["options"], s(p.get("unit")) or "tasks"
    cards = "".join(f'<div><h2>Option {"AB"[i]}</h2><b>{option_name(x["o"])}</b><ul>{"".join(f"<li>{e(t)}</li>" for t in option_terms(deal, p, x["o"]))}</ul></div>' for i, x in enumerate(opts))
    rows = ""
    for i, name in enumerate(("normal", "busiest")):
        rows += f'<tr><td>Your {name} month: {m["come"][i]:,} come in, {opts[0]["months"][i]["coming"]:,} finished</td>' + "".join(f'<td class="n">{c(x["months"][i]["pay"])}</td>' for x in opts) + "</tr>"
        cut = [f'option {"AB"[j]} stops at {x["months"][i]["done"]:,}' for j, x in enumerate(opts) if x["months"][i]["done"] < x["months"][i]["coming"]]
        if cut:
            rows = rows.replace(f"{opts[0]['months'][i]['coming']:,} finished</td>", f"{opts[0]['months'][i]['coming']:,} finished<br><span class=\"src\">{cut[0][0].upper() + ' and '.join(cut)[1:]}, your team takes the rest</span></td>")
    setup = p.get("setup") or {}
    once = number(setup.get("amount")) or 0
    if once:
        rows += f'<tr><td>One time: {e(s(setup.get("what")) or "setup")}</td>' + f'<td class="n">{c(once)}</td>' * 2 + "</tr>"
    k = m["busy_n"]
    rows += f'<tr class="total"><td>First year, {k} busy month{"s" if k > 1 else ""} in it</td>' + "".join(f'<td class="n">{c(x["months"][0]["pay"] * (12 - k) + x["months"][1]["pay"] * k + once)}</td>' for x in opts) + "</tr>"
    rows += '<tr><td>The most a year can cost</td>' + "".join(f'<td class="n">{c(x["o"]["cap"] * 12 + once)}</td>' for x in opts) + "</tr>"
    facts = [("When it's finished", s(p.get("done"))),
             ("If you don't agree", f"Tell us within {number(p.get('done_days')) or 0:g} working days. That one doesn't count until we've looked at it together.")]
    if m["same_at"]:
        flat = next((i for i, x in enumerate(opts) if x["o"].get("kind") == "flat"), None)
        done = next((i for i, x in enumerate(opts) if x["o"].get("kind") == "done"), None)
        if flat == 0 and done == 1:
            facts.append(("Which one?", f"Around {m['same_at']:,} finished a month they cost the same. Under that, B costs less. Over it, A does."))
    if m["person"]:
        facts.append(("What it costs you today", f"{c(m['person'])} each. Those {m['low']:,} are {c(m['low'] * m['person'])} a month."))
    left = m["come"][0] - m["low"]
    if left > 0:
        facts.append(("What it can't finish", f"About {left:,.0f} {unit} a month still need a person. That's your cost, so count it."))
    if p.get("why_more"):
        facts.append(("Why it costs more", s(p["why_more"])))
    body = f"""<h1>{e(seller.get('product') or seller.get('company'))}: the price</h1>
<p class="sub">{e(who)} {e(seller.get('company'))}. {nice(r['today'])}. {e(capital(deal.get('task')))}.</p>
<div class="two">{cards}</div>
<table class="narrow"><tr><th>What you'd pay</th><th class="n">Option A</th><th class="n">Option B</th></tr>{rows}</table>
<h2>Before you sign</h2><table>{''.join(f'<tr><td class="k">{e(a)}</td><td>{e(b)}</td></tr>' for a, b in facts)}</table>
<p class="foot">Questions: {e(seller.get('money_contact') or seller.get('contact') or seller.get('company'))}.</p>"""
    return page("The price", body, draft)


def pilot_rows(deal, r):
    p, m = deal.get("pilot") or {}, r["pilot"]
    seller, buyer = s((deal.get("seller") or {}).get("company")), s((deal.get("buyer") or {}).get("company"))
    c = lambda x: coin(deal, x)
    what = s(p.get("what")) or "tasks"
    tasks = f"{p['tasks']:,}" if isinstance(p.get("tasks"), int) else "[how many]"
    mark = f"{p['pass']:,}" if isinstance(p.get("pass"), int) else "[how many]"
    get = lambda k: nice(p.get(k)) or "[date]"
    then = "[price]"
    if m["then"] and option_ok(m["then"], "", Notes()):
        then = " ".join(option_terms(deal, deal.get("price") or {}, m["then"]))
    elif number(p.get("then_price")):
        then = f"{c(p['then_price'])} a month."
    if p.get("then_setup"):
        then += f" Setup is {c(p['then_setup'])}, once."
    cost = p.get("price")
    rows = [("What happens", f"The agent does {tasks} of your real {what}, from {get('start')} to {get('end')}."),
            ("What you pay", f"{c(cost)} for the whole test." if number(cost) else "Nothing for the test." if cost == 0 else "[price]"),
            ("It passes if", f"{mark} of {tasks} need no correction. {s(p.get('marked_by')) or '[name]'} marks each one, not us."),
            ("If it passes", f"It starts on {get('then_start')}. {then}"),
            ("If it doesn't", f"You owe nothing more. We delete your data by {get('delete_by')} and send you what went wrong."),
            ("Who decides", f"{s(p.get('decider')) or '[name]'}, on {get('decide_on')}.")]
    if p.get("needs"):
        rows.append(("What we need", first_big("; ".join(s(x) for x in p["needs"])) + (f". By {nice(p['needs_by'])}." if day(p.get("needs_by")) else ".")))
    if p.get("stop"):
        rows.append(("How you stop it", s(p["stop"])))
    title = f"{capital(deal.get('task'))}: a {pilot_length(p)} test"
    return title, f"{buyer} and {seller}. {nice(r['today'])}.", rows


def pilot_html(deal, r, draft):
    title, sub, rows = pilot_rows(deal, r)
    names = [s((deal.get(k) or {}).get("company")) for k in ("buyer", "seller")]
    signs = "".join(f"<div><p>For {e(n)}</p><p class='line'>Name and date</p></div>" for n in names)
    body = f"""<h1>{e(title)}</h1><p class="sub">{e(sub)}</p><table class="pilot">{''.join(f'<tr><td class="k">{e(a)}</td><td>{e(b)}</td></tr>' for a, b in rows)}</table>
<div class="sign">{signs}</div>"""
    return page("The test", body, draft)


def pilot_md(deal, r, draft):
    title, sub, rows = pilot_rows(deal, r)
    out = ([f"**DRAFT. Don't send. {draft} still missing.**", ""] if draft else []) + [f"# {title}", "", sub, ""]
    return "\n".join(out + [f"**{a}.** {b}\n" for a, b in rows])


def contract_html(deal, r):
    con, m = deal.get("contract") or {}, r["contract"]
    word = {"there": "There", "half": "Half", "missing": "MISSING", "against": "SAYS THE OPPOSITE"}
    head = "All 6 lines are in your contract" if m["there"] == 6 else f"The 6 lines: {contract_line(m)}"
    rows = ""
    for i, x in enumerate(m["rows"], 1):
        quotes = "".join(f"<blockquote>{e(q)}</blockquote>" for q in x["quotes"]) + (f'<p class="src">{e(x["at"])}</p>' if x["at"] else "")
        lacks = f'<p class="red">Missing: {e(x["lacks"])}</p>' if x["lacks"] and x["status"] == "half" else ""
        add = f'<p><b>{"Write instead" if x["status"] == "against" else "Add"}:</b> {e(x["write"])}</p>' if x["write"] and x["status"] != "there" else ""
        tag = f'<span class="tag{"" if x["status"] == "there" else " ask"}">{word.get(x["status"], "NOT READ")}</span>'
        rows += f'<div class="q"><h2>{i}. {e(x["name"])} {tag}</h2>{quotes}{lacks}{add}</div>'
    cross = "".join(f'<div class="q x"><blockquote>{e(x["quote"])}</blockquote><p>{e(x.get("why"))}</p>' + (f'<p><b>Write instead:</b> {e(x["write"])}</p>' if x.get("write") else "") + "</div>" for x in m["crossed"])
    stop = len(r["by"]["contract"].stop)
    body = f"""<h1>{head}</h1>
<p class="sub">{e(con.get('title') or con.get('file'))}, read on {nice(r['today'])}. For you and your lawyer, not for the buyer.</p>
{f'<div class="draft">Not finished. {stop} to fix.</div>' if stop else ''}{rows}
<h2 class="big2">Lines they'd cross out</h2>{cross}
<p class="foot">This finds words, it isn't legal advice. Words in [brackets] are yours to decide. A lawyer reads it before anyone signs.</p>"""
    return page("Your contract", body)


def gaps_md(deal, r):
    out = ["# What's missing", "", "For you only. Don't send this one.", ""]
    n = r["notes"]
    gaps = [(q, a) for _, q, a in r["answers"] if a.get("status") == "gap"]
    out += ["## Before you send anything", ""] + ([f"{i}. {x}" for i, x in enumerate(n.stop, 1)] or ["Nothing." + (" The contract still needs its missing lines, see contract-check.html." if r["contract"] and r["contract"]["there"] < 6 else " What you asked for is ready.")]) + [""]
    if gaps:
        out += ["## What you don't have, and said so", "", "| They ask | What you'll do | By | Until then |", "|---|---|---|---|"]
        out += ["| " + " | ".join(s(x).replace("|", "/") for x in (q, a.get("plan"), nice(a.get("plan_date")) or "no date", a.get("meanwhile") or "")) + " |" for q, a in gaps] + [""]
    said = [(q, a) for _, q, a in r["answers"] if a.get("status") == "stated"]
    if said:
        out += ["## True, but only because somebody said so", "", "Write each one down in a policy or the contract. Then it's proof.", ""]
        out += [f"- {q} ({s(a.get('said_by'))})" for q, a in said] + [""]
    if n.look:
        out += ["## Worth a second look", ""] + [f"- {x}" for x in n.look] + [""]
    return "\n".join(out)


def part_lines(deal, r):
    """One line for each part: (name, ready?, what it says)."""
    c = lambda x: cash(deal, x)
    out = []
    for p, name in PARTS:
        if p not in r["parts"]:
            continue
        text = ""
        if p == "cfo":
            m = r["money"]
            text = f"{c(m['now_total'])} a month today, {c(m['with_agent'])} with the agent. " + (f"Paid back in month {m['back']}, {c(m['year'])} up after year 1." if m["back"] else "Not paid back in year 1.")
        if p == "security":
            k = {x: sum(a.get("status") == x for _, _, a in r["answers"]) for x in STATUSES}
            text = f"12 questions: {k['proven']} are in your files, {k['stated']} somebody told us, {k['gap']} you don't have yet, {k['ask']} still to ask."
        if p == "form":
            real = [f for f in r["form"] if f.get("status") != "skip"]
            text = f"{sum(f.get('status') in ('proven', 'stated', 'gap') for f in real)} of {len(real)} questions answered."
        if p == "price" and r["price"]["ready"]:
            text = ". ".join(f"{'AB'[i]}: {c(x['months'][0]['pay'])} in a normal month, {c(x['months'][1]['pay'])} in the busiest" for i, x in enumerate(r["price"]["options"])) + "."
        if p == "pilot":
            q = deal.get("pilot") or {}
            text = f"{q['pass']} of {q['tasks']} {s(q.get('what'))}, decision on {nice(q.get('decide_on')) or 'no date'}." if q.get("pass") and q.get("tasks") else ""
        if p == "contract":
            text = f"The 6 lines: {contract_line(r['contract'])}." + (" Fix those before you send it." if r["contract"]["there"] < 6 else "")
        out.append((name, len(r["by"][p].stop), text))
    return out


def headline(r):
    n, con = len(r["notes"].stop), r["contract"]
    if n:
        return f"{n} thing{'s' if n != 1 else ''} to fix before you send"
    holes = con and con["there"] < 6
    if r["parts"] == ["contract"]:
        return "Contract checked. Don't send it yet" if holes else "Contract checked. All 6 lines are there"
    return "Ready to send, but not the contract" if holes else "Ready to send"


def report_html(deal, r, files):
    n, c = r["notes"], lambda x: cash(deal, x)
    word = {"proven": "Written down", "stated": "You said so", "gap": "Don't have it", "ask": "Nobody knows"}
    links = "".join(f'<li><a href="{e(f)}">{e(f)}</a> {e(why)}</li>' for f, why in files)
    status = "".join(f'<tr><td class="k">{e(name)}</td><td><span class="tag{" ask" if stop else ""}">{f"{stop} to fix" if stop else "Checked" if name == "Contract" else "Ready"}</span></td><td>{e(text)}</td></tr>' for name, stop, text in part_lines(deal, r))
    private = []
    if r["money"]:
        m = r["money"]
        if m["price_ceiling"] and m["back"]:
            private.append(f"The CFO page still pays back in a year up to {c(m['price_ceiling'])} a month. Your price is {c(m['fee'])}.")
    if r["price"] and r["price"]["floor"] is not None:
        m = r["price"]
        private.append(f"One finished task costs you {coin(deal, m['floor'])}. Charge less and you lose money." + (f" Charge more than {coin(deal, m['person'])} and it's cheaper for them to keep doing it by hand." if m["person"] else ""))
        for i, x in enumerate(m["options"]):
            a, b = x["months"]
            private.append(f"Option {'AB'[i]}: you keep {c(a['keep'])} of {c(a['pay'])} in a normal month, {c(b['keep'])} of {c(b['pay'])} in the busiest.")
    if r["pilot"] and r["pilot"]["chance"] is not None:
        p, m = deal["pilot"], r["pilot"]
        got = p["measured"]
        often = "almost always" if m["chance"] > 0.985 else f"about {m['chance']:.0%} of the time"
        private.append(f"In your own test it got {got['right']:g} of {got['of']:g} right. If their work is like yours, you pass {p['pass']} of {p['tasks']} {often}.")
    rows = "".join(f'<tr><td>{e(q)}</td><td><span class="tag {"gap2" if a.get("status") == "gap" else e(a.get("status"))}">{word.get(a.get("status"), "?")}</span></td><td class="src">{e("; ".join(dict.fromkeys(s(x.get("file")) for x in a.get("evidence") or [])) or a.get("said_by") or ("ask " + s(a.get("ask_who") or "the owner") if a.get("status") == "ask" else ""))}</td></tr>' for _, q, a in r["answers"])
    conflicts = "".join(f"<li><b>{e(x.get('topic'))}</b>: " + " / ".join(f'{e(y.get("file"))} says "{e(y.get("quote"))}"' for y in x.get("says") or []) + (f" Use: {e(x['use'])}" if x.get("use") else "") + "</li>" for x in deal.get("conflicts") or [] if not x.get("fixed"))
    head = headline(r)
    ul = lambda title, xs: f"<h2>{title}</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in xs) + "</ul>" if xs else ""
    body = f"""<h1>{head}</h1><p class="sub">{e((deal.get('buyer') or {}).get('company') or (deal.get('seller') or {}).get('company'))}. For you only, don't send this page.</p>
<table class="parts">{status}</table>
{('<h2>Fix first</h2><ol>' + ''.join(f'<li>{e(x)}</li>' for x in n.stop) + '</ol>') if n.stop else ''}
{ul("Only you see this", private)}
{f'<h2>The 12 security questions</h2><table>{rows}</table>' if rows else ''}
{f'<h2>Where your own papers disagree</h2><ul>{conflicts}</ul>' if conflicts and set(r["parts"]) & {"security", "contract"} else ''}
{ul("Worth a second look", n.look)}
<h2>Your files</h2><ul>{links}</ul>"""
    return page("Your deal", body, mine=True)


def to_pdf(src, dst):
    for b in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        exe = shutil.which(b) or (b if os.path.exists(b) else None)
        if not exe:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [exe, "--headless", "--disable-gpu", "--no-first-run", "--disable-background-networking", "--disable-component-update", "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND", "--no-pdf-header-footer", f"--user-data-dir={tmp}", f"--print-to-pdf={dst}", "file://" + os.path.abspath(src)]
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                cmd.insert(1, "--no-sandbox")
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=True)
                return os.path.exists(dst)
            except (subprocess.SubprocessError, OSError):
                return False
    return False


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def summary(deal, r):
    n = r["notes"]
    names = " -> ".join(x for x in (s((deal.get(k) or {}).get("company")) for k in ("seller", "buyer")) if x)
    out = [f"{names}: {headline(r)}", ""]
    out += [f"{name:<11}{f'{stop} to fix' if stop else 'checked' if name == 'Contract' else 'ready':<10}  {text}".rstrip() for name, stop, text in part_lines(deal, r)]
    if n.stop:
        out += ["", "Fix first:"] + [f"  {i}. {x}" for i, x in enumerate(n.stop, 1)]
    if n.look:
        out += ["", "Look again:"] + [f"  - {x}" for x in n.look]
    return "\n".join(out)


# ---------- the math for practice ----------

def diy_table(days, day_rate, upkeep_days, running, price, setup):
    build, upkeep = days * day_rate, upkeep_days * day_rate * 12
    theirs, yours = build + upkeep + running * 12, setup + price * 12
    return {"build": build, "upkeep": upkeep, "running": running * 12, "theirs": theirs, "yours": yours,
            "theirs_2": upkeep + running * 12, "yours_2": price * 12}


def cmd_diy(args):
    d = {"currency": args.currency}
    c = lambda x: cash(d, x)
    t = diy_table(args.days, args.day_rate, args.upkeep_days, args.running, args.price, args.setup)
    rows = [("", "They build it", "They buy yours"),
            (f"Build it, {args.days:g} day{'' if args.days == 1 else 's'} at {c(args.day_rate)}", c(t["build"]), c(args.setup) + " setup"),
            (f"Look after it, {args.upkeep_days:g} day{'' if args.upkeep_days == 1 else 's'} a month", c(t["upkeep"]), "included"),
            ("AI and servers, a year", c(t["running"]), "included"),
            ("Your price, a year", "", c(args.price * 12)),
            ("First year", c(t["theirs"]), c(t["yours"])),
            ("Second year", c(t["theirs_2"]), c(t["yours_2"]))]
    for a, b, x in rows:
        print(f"{a:<42}{b:>15}{x:>18}")
    print()
    print("Their side counts only with their numbers. Fill it in together, on the call.")
    for n, mine, theirs in ((1, t["yours"], t["theirs"]), (2, t["yours_2"], t["theirs_2"])):
        gap = mine - theirs
        print(f"Year {n}: you cost {c(gap)} more." if gap > 0 else f"Year {n}: building costs them {c(-gap)} more." if gap else f"Year {n}: the same.")
    if t["yours"] > t["theirs"] or t["yours_2"] > t["theirs_2"]:
        print("Say what they get for the difference in one true sentence. Can't? Then they're right to build it.")


def late_cost(price, days, rate):
    return price * days / 365 * rate / 100


def cmd_late(args):
    d = {"currency": args.currency}
    x = late_cost(args.price, args.days, args.loan)
    print(f"Waiting {args.days:g} more days for {cash(d, args.price)} a year costs you {cash(d, x)} a year, at {args.loan:g}% for a loan.")
    print("Give the days only if you get something back: a longer contract, the setup paid now, a name you may use.")


def draw_buyer(price, rng):
    top = round(price * rng.uniform(0.84, 1.02), -2 if price >= 10000 else 0)
    return {"asked": price, "top": top, "opens": round(top * rng.uniform(0.72, 0.85), -2 if price >= 10000 else 0),
            "wants_days": rng.choice([60, 90]), "least_days": rng.choice([30, 45])}


def cmd_spar(args):
    path = os.path.join(args.root, OUT, "spar.json")
    d = {"currency": args.currency}
    if args.step == "start":
        if not args.price:
            die("spar start needs --price, what you ask for a year.")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        b = draw_buyer(args.price, random.Random(args.seed))
        write(path, json.dumps(b, indent=2) + "\n")
        print("For the AI buyer. Don't tell the seller any of this before the end.")
        print(f"  First offer {cash(d, b['opens'])}. The most you'll pay {cash(d, b['top'])}, and only if you get something for every step up.")
        print(f"  You ask for {b['wants_days']} days to pay. You accept {b['least_days']} if they give something for it.")
        print("  Six messages each, one or two sentences. No threats, no lies about facts. When it's over, run spar end.")
        return 0
    if not os.path.exists(path):
        die("no practice running. Run spar start first.")
    if args.price is None or args.days is None:
        die("spar end needs --price and --days, what you both agreed. No deal? Use --price 0 --days 0.")
    return spar_end(path, args, d)


def spar_end(path, args, d):
    with open(path, encoding="utf-8") as f:
        b = json.load(f)
    c = lambda x: cash(d, x)
    print(f"The buyer's secret: up to {c(b['top'])} a year, and {b['least_days']} days to pay.")
    if not args.price:
        print("No deal. That's right if their last offer was under the number where you walk away. Look at your paper.")
        os.remove(path)
        return
    if args.price > b["top"]:
        print(f"You got {c(args.price)}, over the buyer's limit. The buyer broke its own rule, so don't count this one. Play again.")
    else:
        print(f"You agreed {c(args.price)}. You left {c(b['top'] - args.price)} a year on the table.")
    if args.days > b["least_days"]:
        extra = args.days - b["least_days"]
        print(f"You gave {extra:g} days they didn't need. That costs you {c(late_cost(args.price, extra, args.loan))} a year, at {args.loan:g}% for a loan.")
    os.remove(path)


# ---------- commands ----------

def cmd_start(args):
    folder = os.path.join(args.root, OUT)
    path = os.path.join(folder, "deal.json")
    if os.path.exists(path):
        if not args.only:
            die(f"{path} is already there. Edit it, or move it away first. To add a part: start --only price")
        deal = load(args.root)
        deal["parts"] = chosen(deal, [*chosen(deal), *args.only])
        for k in ("price", "pilot", "contract"):
            if k in args.only and not deal.get(k):
                deal[k] = empty_part(k)
        write(path, json.dumps(deal, indent=2, ensure_ascii=False) + "\n")
        print(f"Added to {path}: {', '.join(args.only)}")
        return
    os.makedirs(folder, exist_ok=True)
    parts = [p for p in PART_IDS if p in (args.only or PART_IDS)]
    deal = {
        "seller": {"company": args.seller, "product": "", "contact": "", "money_contact": ""},
        "buyer": {"company": args.buyer, "champion": "", "cfo": "", "security": ""},
        "task": "", "currency": "$",
    }
    if args.only:
        deal["parts"] = parts
    if "cfo" in parts:
        deal.update(watched_by="", decide_by="", money={"first_saving_month": 1, "today": [], "monthly": [], "one_time": []},
                    terms={k: {"answer": "", "source": {}} for k, _ in TERMS})
    if "security" in parts:
        deal.update(answers=[{"id": q, "status": "ask", "answer": "", "evidence": []} for q, _ in QUESTIONS],
                    actions={"alone": [], "asks": [], "never": []}, touches=[], not_touching=[])
    if "form" in parts:
        deal["form"] = []
    for k in ("price", "pilot", "contract"):
        if k in parts:
            deal[k] = empty_part(k)
    deal["conflicts"] = []
    write(path, json.dumps(deal, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {path}")


def empty_part(part):
    if part == "price":
        return {"task": "", "per_try": {}, "solved": {}, "volume": {}, "person": {}, "fixed": {}, "setup": {}, "done": "", "done_days": None,
                "options": [], "rival": {}, "why_more": "", "ok_by": "", "ok_on": ""}
    if part == "pilot":
        return {"tasks": None, "what": "", "start": "", "end": "", "price": None, "pass": None, "marked_by": "", "decider": "", "decide_on": "",
                "then_start": "", "then_price": None, "delete_by": "", "needs": [], "measured": {}, "ok_by": "", "ok_on": ""}
    return {"file": "", "read_by": "", "read_on": "", "lines": [], "crossed": []}


def cmd_scan(args):
    if not os.path.isdir(args.path):
        die(f"{args.path} isn't a folder.")
    res = scan_code(args.path)
    os.makedirs(os.path.join(args.root, OUT), exist_ok=True)
    write(os.path.join(args.root, OUT, "scan.json"), json.dumps(res, indent=2) + "\n")
    print("Companies in your code:" if res["companies"] else "No known companies found in this code. That's not proof there are none.")
    for c in res["companies"]:
        print(f"  {c['name']} ({c['does']})  {c['at'][0]}")
    if res["hints"]:
        print("\nPlaces to look (a match is not proof, open the file):")
        for h in res["hints"]:
            print(f"  {h['what']}  {', '.join(h['at'][:3])}")
    if res["nothing_for"]:
        print("\nFound nothing for: " + ", ".join(res["nothing_for"]) + ". Ask before you call it a gap.")

def cmd_check(args):
    deal = load(args.root)
    r = run_check(args.root, deal, parts=args.parts)
    print(summary(deal, r))
    return 1 if r["notes"].stop else 0


def form_csv(path, form):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["n", "question", "answer", "where it's written", "answered"])
        for i, q in enumerate(form, 1):
            ask = q.get("status") == "ask"
            gap = q.get("status") == "gap"
            if q.get("status") == "skip":
                w.writerow([q.get("n") or i, s(q.get("question")), "", s(q.get("why")), "skipped"])
                continue
            text = "ASK " + (s(q.get("ask_who")) or "THE OWNER") if ask else s(q.get("answer")) + (" " + stand(q).replace("Not in place yet. ", "", 1) if gap else "")
            row = [q.get("n") or i, s(q.get("question")), text, "" if ask or gap else stand(q), "no" if ask else "yes"]
            w.writerow(["'" + x if isinstance(x, str) and x[:1] in "=+-@" and x else x for x in row])  # never a live formula


def cmd_build(args):
    deal = load(args.root)
    r = run_check(args.root, deal, parts=args.parts)
    out, files = os.path.join(args.root, OUT), []
    for part, name, make, why in (("cfo", "cfo-page", cfo_html, "for the CFO"), ("security", "security-answers", security_html, "for the security team"),
                                  ("price", "price", price_html, "for the buyer"), ("pilot", "pilot", pilot_html, "to sign before the test")):
        if part not in r["parts"]:
            continue
        draft = len(r["by"][part].stop)
        write(os.path.join(out, name + ".html"), make(deal, r, draft))
        files.append((name + ".html", why))
        pdf = os.path.join(out, name + ".pdf")
        if os.path.exists(pdf):
            os.remove(pdf)  # an old PDF must not outlive a new draft
        if not draft and not args.no_pdf and to_pdf(os.path.join(out, name + ".html"), pdf):
            files.append((name + ".pdf", "to attach"))
        if part == "security":
            write(os.path.join(out, "security-answers.md"), security_md(deal, r, draft))
        if part == "pilot":
            write(os.path.join(out, "pilot.md"), pilot_md(deal, r, draft))
    if "contract" in r["parts"]:
        src, pdf = os.path.join(out, "contract-check.html"), os.path.join(out, "contract-check.pdf")
        write(src, contract_html(deal, r))
        files.append(("contract-check.html", "for you and your lawyer"))
        if os.path.exists(pdf):
            os.remove(pdf)
        if not r["by"]["contract"].stop and not args.no_pdf and to_pdf(src, pdf):
            files.append(("contract-check.pdf", "for your lawyer"))
    if "form" in r["parts"]:
        form_csv(os.path.join(out, "form-answers.csv"), r["form"])
        files.append(("form-answers.csv", "the answers, to copy into their file"))
    write(os.path.join(out, "gaps.md"), gaps_md(deal, r))
    files.append(("gaps.md", "what's missing, for you"))
    emails = os.path.join(out, "emails")
    if os.path.isdir(emails):
        files += [(f"emails/{x}", "draft, you send it") for x in sorted(os.listdir(emails)) if not x.startswith(".")]
    if os.path.exists(os.path.join(out, "rehearsal.md")):
        files.append(("rehearsal.md", "the hard questions, practiced"))
    write(os.path.join(out, "report.html"), report_html(deal, r, files))
    print(summary(deal, r))
    print(f"\nOpen {os.path.join(out, 'report.html')}")
    drafts = [name for p, name in PARTS if p in r["parts"] and r["by"][p].stop]
    done = [name for p, name in PARTS if p in r["parts"] and p != "contract" and not r["by"][p].stop]
    if drafts:
        print("Not ready to send yet: " + ", ".join(drafts) + "." + (f" Ready: {', '.join(done)}." if done else ""))


def main(argv=None):
    p = argparse.ArgumentParser(prog="deal_paperwork.py", description="What a company needs to see before it buys your AI.")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("start", cmd_start), ("scan", cmd_scan), ("check", cmd_check), ("build", cmd_build), ("diy", cmd_diy), ("late", cmd_late), ("spar", cmd_spar)):
        q = sub.add_parser(name)
        q.add_argument("--root", default=".", help="folder that holds deal-paperwork/ (default: here)")
        q.set_defaults(fn=fn)
        if name == "start":
            q.add_argument("--seller", default="")
            q.add_argument("--buyer", default="")
            q.add_argument("--only", nargs="+", choices=PART_IDS, metavar="PART", help="only these parts: " + ", ".join(PART_IDS))
        if name == "scan":
            q.add_argument("path")
        if name in ("check", "build"):
            q.add_argument("parts", nargs="*", metavar="PART", help="only these parts: " + ", ".join(PART_IDS))
        if name == "build":
            q.add_argument("--no-pdf", action="store_true")
        if name in ("diy", "late", "spar"):
            q.add_argument("--currency", default="$")
        if name == "diy":
            q.add_argument("--days", type=float, required=True, help="days to build the first version")
            q.add_argument("--day-rate", type=float, required=True, help="what one of those days costs them")
            q.add_argument("--upkeep-days", type=float, required=True, help="days a month to look after it")
            q.add_argument("--running", type=float, required=True, help="AI and servers, a month")
            q.add_argument("--price", type=float, required=True, help="your price a MONTH")
            q.add_argument("--setup", type=float, default=0, help="your one-time setup")
        if name == "late":
            q.add_argument("--price", type=float, required=True, help="your price a year")
            q.add_argument("--days", type=float, required=True, help="how many days later they want to pay")
        if name in ("late", "spar"):
            q.add_argument("--loan", type=float, default=10, help="what a loan costs you, percent a year (default 10)")
        if name == "spar":
            q.add_argument("step", choices=("start", "end"))
            q.add_argument("--price", type=float, help="the price a YEAR")
            q.add_argument("--days", type=float)
            q.add_argument("--seed", type=int, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if getattr(args, "parts", None):
        wrong = [x for x in args.parts if x not in PART_IDS]
        if wrong:
            die(f"no part called {', '.join(wrong)}. Parts: {', '.join(PART_IDS)}.")
    return args.fn(args) or 0


if __name__ == "__main__":
    sys.exit(main())
