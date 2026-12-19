"""Redact PII before text reaches an LLM, using stable placeholders that can be restored afterwards."""
import re


def luhn_ok(number):
    digits = [int(d) for d in re.sub(r"\D", "", number)][::-1]
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2) for i, d in enumerate(digits))
    return 13 <= len(digits) <= 19 and total % 10 == 0


def ssn_ok(ssn):
    area, group, serial = ssn.split("-")
    return area not in ("000", "666") and not area.startswith("9") and group != "00" and serial != "0000"


DETECTORS = [  # (type, pattern, validator)
    ("EMAIL", r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", None),
    ("CARD", r"\b(?:\d[ -]?){12,18}\d\b", luhn_ok),
    ("SSN", r"\b\d{3}-\d{2}-\d{4}\b", ssn_ok),
    ("PHONE", r"(?<!\w)\+?1?[ .-]?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b", None),
    ("IP", r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b", None),
]


class Redactor:
    def __init__(self):
        self.vault = {}    # placeholder -> original
        self.reverse = {}  # original -> placeholder

    def _placeholder(self, kind, value):
        if value not in self.reverse:
            n = sum(k.startswith(f"[{kind}_") for k in self.vault) + 1
            ph = f"[{kind}_{n}]"
            self.reverse[value], self.vault[ph] = ph, value
        return self.reverse[value]

    def redact(self, text):
        for kind, pattern, valid in DETECTORS:
            text = re.sub(pattern, lambda m: m.group() if valid and not valid(m.group())
                          else self._placeholder(kind, m.group()), text)
        return text

    def restore(self, text):
        return re.sub(r"\[[A-Z]+_\d+\]", lambda m: self.vault.get(m.group(), m.group()), text)


if __name__ == "__main__":
    r = Redactor()
    msg = ("Hi, I'm Jane. Email jane.doe@example.com or call (555) 123-4567. "
           "Card 4111 1111 1111 1111, SSN 123-45-6789. Order #1234567890123456. "
           "Also cc jane.doe@example.com.")
    safe = r.redact(msg)
    print("to LLM :", safe)
    reply = "I emailed [EMAIL_1] about card [CARD_1]."
    print("restored:", r.restore(reply))
