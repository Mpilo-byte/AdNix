"""Convert EasyList-style filter lists into declarativeNetRequest rulesets.

Run from the AdNix folder:
    python tools/convert_lists.py

Reads  tools/lists/easylist.txt     and writes extension/rules/ads.json
Reads  tools/lists/easyprivacy.txt  and writes extension/rules/trackers.json

Only network filters are converted. Cosmetic filters, regex filters and
filters with options that declarativeNetRequest cannot express are skipped
and counted in the summary. The "important" option is ignored.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTS_DIR = ROOT / "tools" / "lists"
RULES_DIR = ROOT / "extension" / "rules"

# Chrome guarantees 30,000 static rules per extension across all enabled rulesets.
ADS_LIMIT = 20000
TRACKERS_LIMIT = 10000

BLOCK_PRIORITY = 1
ALLOW_PRIORITY = 2

# The rule cap counts rules, not domains, so rules that differ only in
# requestDomains are merged into rules holding up to this many domains each.
MAX_DOMAINS_PER_RULE = 1000

COSMETIC_MARKERS = ("##", "#@#", "#?#", "#$#", "#%#", "#@$#", "#@%#", "#@?#")
OPTIONS_RE = re.compile(r"^~?[a-z][a-z0-9_-]*(=[^,]*)?(,~?[a-z][a-z0-9_-]*(=[^,]*)?)*$", re.IGNORECASE)
DOMAIN_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")
DOMAIN_ONLY_RE = re.compile(r"^\|\|([a-z0-9]([a-z0-9.-]*[a-z0-9])?)\^$", re.IGNORECASE)

RESOURCE_TYPES = {
    "script": "script",
    "image": "image",
    "stylesheet": "stylesheet",
    "css": "stylesheet",
    "object": "object",
    "xmlhttprequest": "xmlhttprequest",
    "xhr": "xmlhttprequest",
    "subdocument": "sub_frame",
    "ping": "ping",
    "media": "media",
    "font": "font",
    "websocket": "websocket",
    "other": "other",
    "document": "main_frame",
    "doc": "main_frame",
}


def split_options(line):
    """Split a filter into (pattern, option text)."""
    index = line.rfind("$")
    if index != -1 and OPTIONS_RE.match(line[index + 1:]):
        return line[:index], line[index + 1:]
    return line, ""


def parse_domains(value):
    """Parse a domain= value into (included, excluded), or None if unsupported."""
    included, excluded = [], []
    for entry in value.split("|"):
        entry = entry.strip().lower()
        negated = entry.startswith("~")
        host = entry.lstrip("~")
        if not DOMAIN_RE.match(host):
            return None
        (excluded if negated else included).append(host)
    return included, excluded


def parse_options(text):
    """Return (options, None), or (None, reason) when the rule cannot be converted."""
    options = {
        "types": [],
        "excluded_types": [],
        "party": None,
        "domains": [],
        "excluded_domains": [],
        "match_case": False,
    }
    for raw in filter(None, text.split(",")):
        name, _, value = raw.partition("=")
        negated = name.startswith("~")
        name = name.lstrip("~").lower()
        if name == "domain":
            parsed = parse_domains(value)
            if parsed is None:
                return None, "unsupported domain option"
            options["domains"], options["excluded_domains"] = parsed
        elif name in ("third-party", "3p"):
            options["party"] = "firstParty" if negated else "thirdParty"
        elif name in ("first-party", "1p"):
            options["party"] = "thirdParty" if negated else "firstParty"
        elif name == "match-case":
            options["match_case"] = not negated
        elif name == "important":
            continue
        elif name in RESOURCE_TYPES:
            key = "excluded_types" if negated else "types"
            options[key].append(RESOURCE_TYPES[name])
        else:
            return None, "unsupported option: " + name
    return options, None


def clean_pattern(pattern):
    """Tidy a pattern for urlFilter, or return None if declarativeNetRequest cannot take it."""
    if not pattern.startswith("|"):
        pattern = pattern.lstrip("*")
    pattern = pattern.rstrip("*")
    if pattern.startswith("||"):
        body = pattern[2:]
    elif pattern.startswith("|"):
        body = pattern[1:]
    else:
        body = pattern
    if body.endswith("|"):
        body = body[:-1]
    if not body or "|" in body or (pattern.startswith("||") and body.startswith("*")):
        return None
    if not pattern.isascii() or any(char.isspace() for char in pattern):
        return None
    return pattern


def convert(line):
    """Return (rule, tier, None), (None, None, reason), or (None, None, None) for non-filters.

    Tiers decide what survives the rule cap: 0 = domain-anchored blocks,
    1 = exceptions, 2 = other blocks.
    """
    line = line.strip()
    if not line or line[0] in "![":
        return None, None, None
    if any(marker in line for marker in COSMETIC_MARKERS):
        return None, None, "cosmetic filter"

    exception = line.startswith("@@")
    if exception:
        line = line[2:]

    pattern, option_text = split_options(line)
    options, reason = parse_options(option_text)
    if options is None:
        return None, None, reason

    if len(pattern) > 2 and pattern.startswith("/") and pattern.endswith("/"):
        return None, None, "regex filter"

    pattern = clean_pattern(pattern)
    if pattern is None:
        return None, None, "unsupported pattern"

    condition = {}
    domain_match = DOMAIN_ONLY_RE.match(pattern)
    if domain_match:
        condition["requestDomains"] = [domain_match.group(1).lower()]
    else:
        condition["urlFilter"] = pattern
        if options["match_case"]:
            condition["isUrlFilterCaseSensitive"] = True

    if exception and "main_frame" in options["types"]:
        action = {"type": "allowAllRequests"}
        condition["resourceTypes"] = ["main_frame"]
    else:
        action = {"type": "allow" if exception else "block"}
        if options["types"]:
            condition["resourceTypes"] = sorted(set(options["types"]))
        elif options["excluded_types"]:
            condition["excludedResourceTypes"] = sorted(set(options["excluded_types"]))

    if options["party"]:
        condition["domainType"] = options["party"]
    if options["domains"]:
        condition["initiatorDomains"] = options["domains"]
    if options["excluded_domains"]:
        condition["excludedInitiatorDomains"] = options["excluded_domains"]

    rule = {
        "priority": ALLOW_PRIORITY if exception else BLOCK_PRIORITY,
        "action": action,
        "condition": condition,
    }
    if exception:
        tier = 1
    elif pattern.startswith("||"):
        tier = 0
    else:
        tier = 2
    return rule, tier, None


def write_rules(path, rules):
    """Write one rule per line inside a JSON array."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("[\n")
        handle.write(",\n".join(json.dumps(rule, separators=(",", ":")) for rule in rules))
        handle.write("\n]\n")


def merge_domain_rules(entries):
    """Merge rules that differ only in requestDomains into rules with many domains."""
    open_rules = {}
    merged = []
    for tier, index, rule in entries:
        domains = rule["condition"].get("requestDomains")
        if domains is None:
            merged.append((tier, index, rule))
            continue
        rest = {**rule, "condition": {k: v for k, v in rule["condition"].items() if k != "requestDomains"}}
        key = json.dumps([tier, rest], sort_keys=True)
        target = open_rules.get(key)
        if target is None or len(target["condition"]["requestDomains"]) >= MAX_DOMAINS_PER_RULE:
            target = {**rule, "condition": {**rule["condition"], "requestDomains": []}}
            open_rules[key] = target
            merged.append((tier, index, target))
        target["condition"]["requestDomains"].extend(domains)
    return merged


def build_ruleset(name, paths, limit, output):
    """Convert the given lists into one ruleset file and print a summary."""
    skipped = Counter()
    seen = set()
    entries = []
    lines_read = 0
    duplicates = 0

    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                lines_read += 1
                rule, tier, reason = convert(line)
                if rule is None:
                    if reason:
                        skipped[reason] += 1
                    continue
                key = json.dumps(rule, sort_keys=True)
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                entries.append((tier, len(entries), rule))

    converted = len(entries)
    entries = merge_domain_rules(entries)
    entries.sort(key=lambda entry: (entry[0], entry[1]))
    kept = entries[:limit]
    rules = [{"id": index, **entry[2]} for index, entry in enumerate(kept, start=1)]
    write_rules(output, rules)

    print(f"{name}: {len(paths)} list file(s), {lines_read:,} lines read")
    print(f"  converted (unique): {converted:,}  (duplicates removed: {duplicates:,})")
    print(f"  after merging:      {len(entries):,} rules")
    print(f"  kept:               {len(rules):,}  (limit {limit:,}) -> {output.relative_to(ROOT)}")
    print(f"  dropped by limit:   {len(entries) - len(rules):,}")
    print("  skipped:")
    for reason, count in skipped.most_common():
        print(f"    {count:>8,}  {reason}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert EasyList-style lists into AdNix declarativeNetRequest rulesets."
    )
    parser.add_argument("--ads", nargs="+", type=Path, default=[LISTS_DIR / "easylist.txt"],
                        help="filter list file(s) for ads.json")
    parser.add_argument("--trackers", nargs="+", type=Path, default=[LISTS_DIR / "easyprivacy.txt"],
                        help="filter list file(s) for trackers.json")
    parser.add_argument("--ads-limit", type=int, default=ADS_LIMIT, help="maximum rules in ads.json")
    parser.add_argument("--trackers-limit", type=int, default=TRACKERS_LIMIT,
                        help="maximum rules in trackers.json")
    args = parser.parse_args()

    missing = [str(path) for path in args.ads + args.trackers if not path.is_file()]
    if missing:
        sys.exit("Missing list file(s): " + ", ".join(missing))

    build_ruleset("ads", args.ads, args.ads_limit, RULES_DIR / "ads.json")
    build_ruleset("trackers", args.trackers, args.trackers_limit, RULES_DIR / "trackers.json")


if __name__ == "__main__":
    main()