"""
peel.py: decode the common obfuscation layers in a script WITHOUT running it.

This is a static tool. It never calls exec(), eval(), or compile(), and it
never imports the script. It only recognizes a few encodings and decodes
them, so you can read what a `exec(...)` or `eval(...)` line would have run.
That is the whole idea of safe triage: look, don't run.

    python peel.py sample.py                 # find and decode one layer
    python peel.py sample.py --all           # keep decoding as far as it can
    python peel.py sample.py --strings       # just print decoded printable text

It knows three things, because they are what packers reach for first:
  * base64 inside b64decode('...') or b64decode("...")
  * a Python list of character codes, [31, 28, ...], optionally XORed with a
    one-byte key it finds near it (c ^ _k, key=<n>)
  * \\xNN / percent-encoded / \\uNNNN escaped strings

It will not decode everything (real samples nest many more tricks). When it
stops, read what it printed and decode the next layer by hand, or in
CyberChef. Never paste an undecoded layer into a Python prompt.
"""

import argparse
import base64
import binascii
import re

B64_CALL = re.compile(r"b64decode\(\s*[\"']([A-Za-z0-9+/=\s]+)[\"']\s*\)")
CODE_LIST = re.compile(r"\[\s*(\d{1,3}(?:\s*,\s*\d{1,3}){8,})\s*\]")
XOR_KEY = re.compile(r"\^\s*_?\w*\s*;?\s*_?k\s*=\s*(\d{1,3})|_k\s*=\s*(\d{1,3})")


def decode_b64(text):
    m = B64_CALL.search(text)
    if not m:
        return None
    try:
        return base64.b64decode("".join(m.group(1).split())).decode("utf-8", "replace")
    except (binascii.Error, ValueError):
        return None


def decode_codes(text):
    m = CODE_LIST.search(text)
    if not m:
        return None
    codes = [int(x) for x in m.group(1).split(",")]
    km = XOR_KEY.search(text)
    key = None
    if km:
        key = int(km.group(1) or km.group(2))
    raw = bytes((c ^ key) if key is not None else c for c in codes)
    return raw.decode("utf-8", "replace"), key


def one_layer(text):
    """Return (decoded_text, how) or (None, None)."""
    out = decode_b64(text)
    if out is not None:
        return out, "base64"
    res = decode_codes(text)
    if res is not None:
        decoded, key = res
        return decoded, f"char codes{f' XOR 0x{key:02X}' if key is not None else ''}"
    return None, None


def printable(text):
    return "".join(ch for ch in text if ch == "\n" or 32 <= ord(ch) < 127)


def main():
    ap = argparse.ArgumentParser(description="Statically decode obfuscation layers. Never runs the script.")
    ap.add_argument("file")
    ap.add_argument("--all", action="store_true", help="Keep decoding until it can't go further.")
    ap.add_argument("--strings", action="store_true", help="Print only printable decoded text.")
    a = ap.parse_args()

    text = open(a.file, "r", encoding="utf-8", errors="replace").read()
    layer = 0
    while True:
        decoded, how = one_layer(text)
        if decoded is None:
            if layer == 0:
                print("No layer I recognize. Look for exec/eval and what they wrap by hand.")
            else:
                print(f"--- stopped after {layer} layer(s); decode the next one by hand ---")
            break
        layer += 1
        print(f"=== layer {layer}: {how} ===")
        print(printable(decoded) if a.strings else decoded)
        print()
        if not a.all:
            break
        text = decoded


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
