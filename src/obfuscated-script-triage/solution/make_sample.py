"""
make_sample.py: build ../sample.py, a deliberately obfuscated TRAINING
script, from the clean payload below.

The payload is inert on purpose. Even if someone runs it, it does not touch
the network and does not install anything: it prints a banner and writes one
harmless marker file to the temp folder. It *contains* realistic-looking
strings (a fake command-and-control URL on a `.invalid` domain, a persistence
command as a plain string that is never executed) so there is something to
find during triage, but none of it is wired up to do anything.

The point of the exercise is to peel the layers *without running the script*.
This generator shows exactly how the layers were built, so the solution can
explain each one.

Layers, outermost first:
    1. a tiny loader that base64-decodes layer 2 and exec()s it
    2. a loader that rebuilds layer 3 from a list of character codes, XORed
       with a one-byte key, and exec()s it
    3. the clean payload (../solution/payload.py), as text

    python make_sample.py
"""

import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = 0x3C


def layer3_text():
    with open(os.path.join(HERE, "payload.py"), "r", encoding="utf-8") as f:
        return f.read()


def layer2_text(payload):
    codes = [b ^ KEY for b in payload.encode("utf-8")]
    # A loader that un-XORs the codes and runs the result. Written on as few
    # lines as possible, the way a real packer emits it.
    return (
        "import sys as _s\n"
        f"_k={KEY}\n"
        f"_d=bytes(c^_k for c in {codes})\n"
        "exec(compile(_d.decode('utf-8'),'<benchsvc>','exec'))\n"
    )


def layer1_text(layer2):
    blob = base64.b64encode(layer2.encode("utf-8")).decode("ascii")
    return (
        "# benchsvc updater stub - do not edit\n"
        "import base64 as _b\n"
        f"exec(_b.b64decode('{blob}'))\n"
    )


def main():
    payload = layer3_text()
    sample = layer1_text(layer2_text(payload))
    out = os.path.join(HERE, "..", "sample.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write(sample)
    print(f"Wrote {os.path.normpath(out)} ({len(sample)} bytes)")


if __name__ == "__main__":
    main()
