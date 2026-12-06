"""
iocs.py: pull indicators of compromise (IOCs) out of decoded text.

An IOC is something you could search for elsewhere to find the same thing:
a domain, a URL, an IP address, a file path, a persistence command, a
mutex name. After you have peeled a sample to cleartext, this lists the
ones worth writing down.

    python peel.py ../sample.py --all | python solution/iocs.py
    python solution/iocs.py decoded.txt

This reads text only; it never runs anything.
"""

import re
import sys

PATTERNS = {
    "URL": re.compile(r"https?://[^\s\"'|)]+"),
    "domain": re.compile(r"\b(?:[a-z0-9-]+\.)+(?:invalid|com|net|org|ru|cn|xyz|top|info)\b", re.I),
    "IPv4": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "Windows path": re.compile(r"%[A-Z]+%\\[^\s\"']+|[A-Za-z]:\\[^\s\"']+"),
    "persistence / exec": re.compile(r"\b(?:schtasks|reg add|New-ScheduledTask|HKCU|HKLM|CurrentVersion\\Run|crontab|systemctl)\b", re.I),
    "registry Run key": re.compile(r"(?:HKLM|HKCU)\\[^\s\"']*Run[^\s\"']*", re.I),
}


def main():
    text = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
    for label, pat in PATTERNS.items():
        hits = sorted(set(m.group(0) for m in pat.finditer(text)))
        # Drop IPs that are really version numbers etc. by requiring 4 octets 0-255
        if label == "IPv4":
            hits = [h for h in hits if all(0 <= int(o) <= 255 for o in h.split("."))]
        if hits:
            print(f"{label}:")
            for h in hits:
                print(f"    {h}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
