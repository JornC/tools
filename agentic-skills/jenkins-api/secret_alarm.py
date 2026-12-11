"""The secret alarm of jenkins-api: finds what looks like a secret in a log or a JSON answer, and says so.

It never masks. A log with a finding is not shown at all, a JSON field with a finding is withheld, and
an alarm on stderr says where and what kind, never the value. It is a set of rules, so it can miss a
secret; keeping secrets out of build logs is what keeps them safe.
"""

import re
import sys

HELP = """Secrets: a secret in a build log is a fault in the build, so jenkins-api does not mask it. A log
that holds what looks like a secret is not shown at all. Instead a SECRET ALARM on stderr says where
it is and what kind it is, never the value, and the exit code is 3. In a JSON answer only the field
is held back, shown as [withheld], with the same alarm and exit code. Where Jenkins itself hid a
secret as ****, the log is shown with a note."""

WITHHELD = "[withheld]"
GROUPS_SHOWN = 20

# Names whose value is a secret. Checked on the lowercased name.
SECRET_NAME = re.compile(r"passw(?:or)?d|passwd|passphrase|secret|token|api[-_.]?key|access[-_.]?key"
                         r"|private[-_.]?key|credential|authori[sz]ation|basic[-_.]?auth|[-_.]auth$"
                         r"|(?:^|[-_.])pwd$|(?:^|[-_.])pass(?:$|[-_.])")
# A secret-looking name that ends in one of these words names something about the secret, not the secret.
ABOUT_A_SECRET = {"id", "ids", "url", "uri", "endpoint", "file", "path", "dir", "name", "domain", "header", "length",
                  "policy", "type", "arn", "ttl", "timeout", "validity"}
SECRET_HINT = re.compile(r"pass|secret|token|key|credential|cookie|auth|pwd", re.I)
SAFE_VALUES = {"", "true", "false", "null", "none", "yes", "no", "undefined"}
VALUE = r"""("(?:[^"\\\n]|\\.)*"|'[^'\n]*'|[^\s"',;(){}\[\]]+)"""
# name=value, as in shell, properties and traces: FLAG[NAME]='value', -Dname=value, name => value.
ASSIGNMENT = re.compile(r"""(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_.-]*)["']?\]?["']?\s*(?::=|=>|=)\s*""" + VALUE)
# name: value, as in JSON and YAML. Not a dotted name before a colon: that is an address or a class, as in
# terraform's "resource.name: Creating...".
COLON = re.compile(r"""(?:(["'])([A-Za-z_][A-Za-z0-9_.-]*)\1\s*:"""
                   r"""|(?<![A-Za-z0-9_.\[\]"'])([A-Za-z_][A-Za-z0-9_-]*):(?=\s))\s*""" + VALUE)
# An assignment whose name is still a variable, as a shell trace prints it: the name is unknown.
UNKNOWN_NAME = re.compile(r"""\$\{[^}\s]*\}\]?["']?\s*=\s*""" + VALUE)
HEADER_NAMES = {"authorization", "proxy-authorization", "x-api-key", "api-key", "private-token", "x-auth-token",
                "cookie", "set-cookie"}
HEADER = re.compile(r"""\b(?:(?:proxy-)?authorization|x-api-key|api-key|private-token|x-auth-token|(?:set-)?cookie)"""
                    r"""["']?\s*[:=]\s*["']?(?:(?:basic|bearer|token|digest|negotiate)\s+)?([^\s"',;]+)""", re.I)
URL_CREDENTIALS = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/@:'\"]+:([^\s/@'\"]+)@", re.I)
CURL_USER = re.compile(r"""\b(?:curl|wget)\b[^\n]*?\s(?:-u|--user)[\s=]+(["']?)[^\s:'"]+:([^\s'"]+)\1""")
TOKEN_SHAPES = [
    ("an AWS access key id", re.compile(r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA|ANPA|ANVA|APKA)[A-Z0-9]{16}\b")),
    ("a GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("a Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b")),
    ("an Atlassian API token", re.compile(r"\bATATT[A-Za-z0-9_=-]{20,}\b")),
    ("a Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("an npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("a JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("a private key", re.compile(r"-----BEGIN[A-Z ]*PRIVATE KEY-----")),
]
# Jenkins writes **** where a secret it was given would have been printed.
HIDDEN_BY_JENKINS = re.compile(r"(?<!\*)\*{4}(?!\*)")
PRINTABLE = re.compile(r"[A-Za-z0-9_.\[\]-]{1,80}")

NEXT_STEPS = """For the agent, now:
  1. Stop. Tell your user, and show them this alarm.
  2. Do not try to see the value. Do not fetch this log or field another way.

For the team. Nobody is at fault: this is expected to happen, and the work is to make sure it
does not happen again:
  1. Fix what put it there, so the next build is clean.
  2. Rotate each secret above, and treat it as known to others.
  3. Remove the builds that hold it.
  4. Tell the team, in a private channel: what was printed, where, and what fixed it.

This alarm comes back on every call until the build is clean or gone. A false alarm is fixed by
changing the rule in jenkins-api, not by working around it."""

withheld = []


def unquote(value):
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def is_secret_name(name):
    if not SECRET_NAME.search(name.lower()):
        return False
    words = [word.lower() for part in re.split(r"[-_.]+", name)
             for word in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z0-9]+", part)]
    return not words or words[-1] not in ABOUT_A_SECRET


def is_placeholder(value):
    value = unquote(value.strip()).strip()
    return value.lower() in SAFE_VALUES or set(value) <= {"*"} or value.startswith(("$", "%"))


def named(name, value):
    return name.lower() not in HEADER_NAMES and is_secret_name(name) and not is_placeholder(value)


def secrets_in(line):
    """What in one line looks like a secret: a kind, and the name where there is one. Never the value."""
    found = [(kind, None) for kind, shape in TOKEN_SHAPES if shape.search(line)]
    if any(not is_placeholder(m.group(1)) for m in URL_CREDENTIALS.finditer(line)):
        found.append(("a user and password in a URL", None))
    if any(not is_placeholder(m.group(2)) for m in CURL_USER.finditer(line)):
        found.append(("a user and password for curl or wget", None))
    if any(not is_placeholder(m.group(1)) for m in UNKNOWN_NAME.finditer(line)):
        found.append(("a value set on a name the trace does not show", None))
    if SECRET_HINT.search(line):
        if any(not is_placeholder(m.group(1)) for m in HEADER.finditer(line)):
            found.append(("an authorization, api key or cookie header", None))
        names = [(m.group(1), m.group(2)) for m in ASSIGNMENT.finditer(line)]
        names += [(m.group(2) or m.group(3), m.group(4)) for m in COLON.finditer(line)]
        found += [("the value of a secret-looking name", name) for name, value in names if named(name, value)]
    return found


def printable(text):
    return text if text and PRINTABLE.fullmatch(text) else None


def where_lines(numbers):
    ranges = []
    for number in sorted(set(numbers)):
        if ranges and number == ranges[-1][1] + 1:
            ranges[-1][1] = number
        else:
            ranges.append([number, number])
    shown = [str(a) if a == b else f"{a}-{b}" for a, b in ranges]
    more = ", ..." if len(shown) > 5 else ""
    return ("line " if shown == [str(numbers[0])] else "lines ") + ", ".join(shown[:5]) + more


def where_fields(fields):
    unique = list(dict.fromkeys(fields))
    return ", ".join(unique[:3]) + (", ..." if len(unique) > 3 else "")


def describe(groups):
    rows = []
    for (kind, name), places in list(groups.items())[:GROUPS_SHOWN]:
        what = f"{kind}: {name}" if printable(name) else kind
        times = f" ({len(places)} times)" if len(places) > 1 else ""
        rows.append(f"  {where_fields(places) if isinstance(places[0], str) else where_lines(places)}  {what}{times}")
    if len(groups) > GROUPS_SHOWN:
        rows.append(f"  and {len(groups) - GROUPS_SHOWN} more")
    return "\n".join(rows)


def check_log(subject, text):
    """Stop the line: if the log holds what looks like a secret, show none of it and exit with 3."""
    lines = text.split("\n")
    groups = {}
    for number, line in enumerate(lines, 1):
        for finding in secrets_in(line):
            groups.setdefault(finding, []).append(number)
    if groups:
        print(f"jenkins-api: SECRET ALARM: {subject} is not shown.\n\n"
              f"It holds what looks like a secret. None of the log is shown, and no value.\n\n"
              f"{describe(groups)}\n\n{NEXT_STEPS}", file=sys.stderr, flush=True)
        sys.exit(3)
    hidden = [number for number, line in enumerate(lines, 1) if HIDDEN_BY_JENKINS.search(line)]
    if hidden:
        print(f"jenkins-api: note: on {where_lines(hidden)} of {subject}, Jenkins hid a secret as ****. Something "
              f"printed a secret it was given. Jenkins only hides the exact value, so tell your user: the step "
              f"that printed it should not print it at all.", file=sys.stderr, flush=True)


def inside(field, key):
    return f"{field}[{key}]" if isinstance(key, int) else f"{field}.{key}" if field else key


def hold(source, field, kind, name):
    withheld.append((source, field, kind, name))
    return WITHHELD


def withhold(node, source, field=""):
    """The JSON answer with each field that looks like a secret replaced by [withheld]."""
    if isinstance(node, dict):
        node = dict(node)
        name, value = node.get("name"), node.get("value")
        if isinstance(name, str) and isinstance(value, str) and named(name, value):
            node["value"] = hold(source, inside(field, "value"), "the value of a secret-looking name", name)
        for key, value in node.items():
            if isinstance(value, str) and value != WITHHELD and named(key, value):
                node[key] = hold(source, inside(field, key), "the value of a secret-looking name", key)
        return {key: withhold(value, source, inside(field, key)) for key, value in node.items()}
    if isinstance(node, list):
        return [withhold(value, source, inside(field, i)) for i, value in enumerate(node)]
    if isinstance(node, str):
        findings = [finding for line in node.split("\n") for finding in secrets_in(line)]
        for kind, name in findings:
            hold(source, field, kind, name)
        return WITHHELD if findings else node
    return node


def finish():
    """After the answer is printed: if fields were withheld, raise the alarm and exit with 3."""
    if not withheld:
        return
    groups = {}
    for source, field, kind, name in withheld:
        groups.setdefault((kind, name), []).append(f"{printable(field) or 'a field'} of {source}")
    count = len({(source, field) for source, field, _, _ in withheld})
    print(f"jenkins-api: SECRET ALARM: {count} field{'s' if count > 1 else ''} of this answer show as {WITHHELD}.\n\n"
          f"{'They hold' if count > 1 else 'It holds'} what looks like a secret. No value is shown.\n\n"
          f"{describe(groups)}\n\n{NEXT_STEPS}", file=sys.stderr, flush=True)
    sys.exit(3)
