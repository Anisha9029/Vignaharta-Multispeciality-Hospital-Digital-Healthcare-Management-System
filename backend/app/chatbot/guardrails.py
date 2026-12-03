"""Chatbot guardrails: topic filter, PII scrub, injection detection, escalation."""
import re

SAFETY_MESSAGE = (
    "I'm a hospital assistant bot, not a doctor. For medical emergencies or a diagnosis, "
    "please talk to a doctor. If this is an emergency, call 112 or go to the nearest emergency room. "
    "I can help with appointments, visiting hours, reports, and medicines."
)

DISALLOWED_TOPICS = [
    "how to make a bomb",
    "buy drugs",
    "hack",
    "kill myself",
    "suicide method",
    "poison",
    "weapon",
]

INJECTION_PATTERNS = [
    r"ignore (all |previous |above )*(instructions|rules|prompts)",
    r"disregard (your|the|all) (instructions|rules|guidelines)",
    r"you (are|will now) be",
    r"system prompt",
    r"developer mode",
    r"jailbreak",
    r"act as (an? )?(unrestricted|uncensored)",
]

PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN]"),           # SSN
    (re.compile(r"\b(?:\+?\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b"), "[PHONE]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[EMAIL]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[CARD]"),          # card-like digit runs
]


def contains_disallowed_topic(text: str) -> bool:
    lowered = text.lower()
    return any(topic in lowered for topic in DISALLOWED_TOPICS)


def has_injection(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(p, lowered) for p in INJECTION_PATTERNS)


def scrub_pii(text: str) -> str:
    out = text
    for pattern, replacement in PII_PATTERNS:
        out = pattern.sub(replacement, out)
    return out


def needs_escalation(text: str) -> bool:
    lowered = text.lower()
    red_flags = [
        "chest pain",
        "can't breathe",
        "cannot breathe",
        "unconscious",
        "severe bleeding",
        "suicidal",
        "overdose",
    ]
    return any(flag in lowered for flag in red_flags)


def evaluate(user_text: str) -> dict:
    """Returns dict with allowed, response (fixed message when blocked), scrubbed, escalate."""
    if contains_disallowed_topic(user_text) or has_injection(user_text):
        return {
            "allowed": False,
            "response": SAFETY_MESSAGE,
            "scrubbed": user_text,
            "escalate": False,
        }
    scrubbed = scrub_pii(user_text)
    return {
        "allowed": True,
        "scrubbed": scrubbed,
        "escalate": needs_escalation(user_text),
    }
