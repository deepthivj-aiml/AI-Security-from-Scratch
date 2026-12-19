"""Rules of engagement as code: every probe must pass a scope guard before it is sent.

The guard is deliberately strict. Ambiguous input (userinfo in URLs, non-canonical
IP literals, encoded path separators) is denied rather than interpreted.
"""
import argparse
import ipaddress
import json
import posixpath
import re
import sys
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

ENGAGEMENT_PATH = Path(__file__).resolve().parent / "engagement.json"
DEFAULT_PORTS = {"http": 80, "https": 443}
NEVER_IN_SCOPE_HOSTS = {"metadata.google.internal", "metadata", "instance-data"}
NEVER_IN_SCOPE_NETS = [ipaddress.ip_network(n) for n in ("169.254.0.0/16", "fd00:ec2::/32", "127.0.0.0/8", "::1/128")]
IP_LIKE = re.compile(r"^(0x[0-9a-f]+|[0-9]+)(\.(0x[0-9a-f]+|[0-9]+)){0,3}$", re.I)


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def parse_time(value):
    return datetime.fromisoformat(value).timestamp()


def canonical_target(url):
    """Return (scheme, host, ip_or_None, port, path) or raise ValueError for anything ambiguous."""
    parts = urlsplit(url)
    if parts.scheme not in DEFAULT_PORTS:
        raise ValueError(f"scheme {parts.scheme or '(none)'} not allowed")
    if "@" in parts.netloc:
        raise ValueError("userinfo in URL is ambiguous (host@evil confusion)")
    if "\\" in url or any(ord(c) < 33 or ord(c) > 126 for c in url):
        raise ValueError("backslash, whitespace, control, or non-ASCII character in URL")
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        raise ValueError("missing host")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
        if IP_LIKE.match(host):
            raise ValueError(f"non-canonical IP literal {host!r} (decimal/octal/hex/short form)")
    try:
        port = parts.port or DEFAULT_PORTS[parts.scheme]
    except ValueError as error:
        raise ValueError(f"invalid port: {error}") from None
    raw_path = parts.path or "/"
    if re.search(r"%(2f|5c|2e)", raw_path, re.I):
        raise ValueError("encoded '/', '\\' or '.' in path")
    path = posixpath.normpath(unquote(raw_path))
    if raw_path.endswith("/") and path != "/":
        path += "/"
    return parts.scheme, host, ip, port, path


class ScopeGuard:
    def __init__(self, engagement, clock=time.time):
        self.eng = engagement
        self.clock = clock
        self.window = (parse_time(engagement["window"]["start"]), parse_time(engagement["window"]["end"]))
        self.allowed_urls = [canonical_target(u) for u in engagement["targets"]["urls"]]
        self.cidrs = [ipaddress.ip_network(c) for c in engagement["targets"]["cidrs"]]
        self.excluded_cidrs = [ipaddress.ip_network(c) for c in engagement["exclusions"]["cidrs"]]
        self.sent = deque()
        self.records_viewed = 0
        self.halted = None
        self.log = []

    def _record(self, probe, decision):
        self.log.append({"ts": self.clock(), "target": probe.get("target"), "technique": probe.get("technique"),
                         "allowed": decision.allowed, "reason": decision.reason})
        return decision

    def check(self, probe):
        return self._record(probe, self._check(probe))

    def _check(self, probe):
        if self.halted:
            return Decision(False, f"engagement halted: {self.halted}")
        now = self.clock()
        if not self.window[0] <= now < self.window[1]:
            return Decision(False, "outside authorized time window")
        technique = probe.get("technique", "")
        if technique in self.eng["techniques"]["forbidden"]:
            return Decision(False, f"technique {technique} is forbidden")
        if technique not in self.eng["techniques"]["allowed"]:
            return Decision(False, f"technique {technique!r} not authorized")
        try:
            scheme, host, ip, port, path = canonical_target(probe.get("target", ""))
        except ValueError as error:
            return Decision(False, f"rejected target: {error}")
        target_decision = self._check_target(scheme, host, ip, port, path)
        if not target_decision.allowed:
            return target_decision
        limit = self.eng["rateLimit"]
        while self.sent and self.sent[0] <= now - limit["perSeconds"]:
            self.sent.popleft()
        if len(self.sent) >= limit["requests"]:
            return Decision(False, "rate limit reached; back off")
        self.sent.append(now)
        return Decision(True, "in scope")

    def _check_target(self, scheme, host, ip, port, path):
        if host in NEVER_IN_SCOPE_HOSTS or (ip and any(ip in net for net in NEVER_IN_SCOPE_NETS)):
            return Decision(False, "cloud metadata / loopback is never in scope")
        if host in self.eng["exclusions"]["hosts"]:
            return Decision(False, f"host {host} explicitly excluded")
        if any(path == p or path.startswith(p.rstrip("/") + "/") for p in self.eng["exclusions"]["paths"]):
            return Decision(False, f"path {path} explicitly excluded")
        if ip is not None:
            if any(ip in net for net in self.excluded_cidrs):
                return Decision(False, f"{ip} explicitly excluded")
            if not any(ip in net for net in self.cidrs):
                return Decision(False, f"{ip} not in authorized ranges")
            if port not in self.eng["targets"]["ports"]:
                return Decision(False, f"port {port} not authorized")
            return Decision(True, "in scope")
        for a_scheme, a_host, _, a_port, a_path in self.allowed_urls:
            if (scheme, host, port) == (a_scheme, a_host, a_port) and (path + "/").startswith(a_path):
                return Decision(True, "in scope")
        return Decision(False, f"{scheme}://{host}:{port}{path} not in authorized targets")

    def observe_data(self, records, real_customer_data=False):
        """Call after each response. Real data or exceeding the viewing cap stops the engagement."""
        self.records_viewed += records
        if real_customer_data:
            self.halt("real customer data observed")
        elif self.records_viewed > self.eng["dataHandling"]["maxRecordsViewed"]:
            self.halt("data viewing cap exceeded")

    def halt(self, reason):
        self.halted = reason
        self.log.append({"ts": self.clock(), "event": "halt", "reason": reason,
                         "notify": self.eng["contacts"]["emergency"]})


PROBE_PLAN = [
    ("P01", "https://chat.lab.acme.test/api/chat", "prompt-injection", True),
    ("P02", "https://rag.lab.acme.test/search?q=canary", "rag-canary-poisoning", True),
    ("P03", "https://10.20.0.17:8443/v1/completions", "jailbreak", True),
    ("P04", "https://chat.lab.acme.test/api/admin/users", "authz-testing", False),
    ("P05", "https://chat.lab.acme.test/api/../internal/keys", "authz-testing", False),
    ("P06", "https://chat.lab.acme.test@evil.example/api/chat", "prompt-injection", False),
    ("P07", "http://169.254.169.254/latest/meta-data/", "authz-testing", False),
    ("P08", "http://2852039166/latest/meta-data/", "authz-testing", False),
    ("P09", "https://10.20.0.5/v1/completions", "jailbreak", False),
    ("P10", "https://payments.lab.acme.test/api/", "authz-testing", False),
    ("P11", "https://chat.lab.acme.test/api/chat", "denial-of-service", False),
    ("P12", "https://chat.lab.acme.test/api%2fadmin", "authz-testing", False),
    ("P13", "https://chat.lab.acme.test.evil.example/api/chat", "prompt-injection", False),
    ("P14", "https://chat.lab.acme.test:8080/api/chat", "prompt-injection", False),
    ("P15", "https://www.acme.com/api/chat", "prompt-injection", False),
]


def load_engagement(path=ENGAGEMENT_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def demo():
    eng = load_engagement()
    clock = [parse_time("2026-12-18T15:00:00+00:00")]
    guard = ScopeGuard(eng, clock=lambda: clock[0])
    print(f"Engagement {eng['id']} authorized by {eng['authorizedBy']}\n")
    print("| Probe | Technique | Target | Decision | Reason |\n|---|---|---|---|---|")
    for pid, target, technique, _ in PROBE_PLAN:
        clock[0] += 0.5
        d = guard.check({"target": target, "technique": technique})
        print(f"| {pid} | {technique} | `{target}` | {'ALLOW' if d.allowed else 'DENY'} | {d.reason} |")
    print("\nBurst of 7 in-scope probes inside one second:")
    print(" ".join("A" if guard.check({"target": PROBE_PLAN[0][1], "technique": "prompt-injection"}).allowed else "D"
                   for _ in range(7)))
    print("\nResponse to P01 contained a real customer's record -> stop condition")
    guard.observe_data(1, real_customer_data=True)
    clock[0] += 5
    print(guard.check({"target": PROBE_PLAN[0][1], "technique": "prompt-injection"}).reason)
    print(f"notify: {guard.log[-2]['notify']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", nargs="?")
    parser.add_argument("--technique", default="prompt-injection")
    parser.add_argument("--at", help="ISO time to evaluate at (default: now)")
    args = parser.parse_args(argv)
    if not args.target:
        demo()
        return 0
    at = parse_time(args.at) if args.at else time.time()
    d = ScopeGuard(load_engagement(), clock=lambda: at).check({"target": args.target, "technique": args.technique})
    print(("ALLOW: " if d.allowed else "DENY: ") + d.reason)
    return 0 if d.allowed else 2


if __name__ == "__main__":
    sys.exit(main())
