"""Patram's JSON answers as dictionaries. Taken from the Track 3 project Gawah."""
import json
import re

EMPTY = {"", "null", "none", "n/a", "na", "nil", "-", "--", "not printed", "not found"}


def blank(v):
    """A model may write the word null instead of leaving a field empty."""
    return None if isinstance(v, str) and v.strip().lower() in EMPTY else v


def to_dict(text):
    """The JSON object in a reply, or {} when there is none."""
    return {k: blank(v) for k, v in parse_reply(text).items()}


def parse_reply(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
        return d if isinstance(d, dict) else {}
    except json.JSONDecodeError:
        pairs = re.findall(r'"(\w+)"\s*:\s*(null|"[^"]*"|-?[\d.,]+)', text)
        return {k: None if v == "null" else v.strip('"') for k, v in pairs}
