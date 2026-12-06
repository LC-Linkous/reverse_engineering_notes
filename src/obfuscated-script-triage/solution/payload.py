# ---------------------------------------------------------------------------
# TRAINING SAMPLE - the clean payload hidden inside ../sample.py
#
# This is INERT. It does not use the network and does not install anything.
# It only prints a banner and writes one harmless marker file to the temp
# folder, so that - if you ever did run it in a sandbox - you could confirm
# what it did.
#
# The two realistic-looking strings below (C2 and PERSIST) are here to give
# triage something to find. Neither is ever used: C2 is a non-existent
# `.invalid` domain, and PERSIST is only a string literal, never executed.
# ---------------------------------------------------------------------------
import os
import tempfile

BANNER = "[benchsvc] training sample ran"

# A fake command-and-control address. `.invalid` is reserved and never
# resolves (RFC 2606), so this cannot connect anywhere even by accident.
C2 = "https://" + "update-cdn" + "." + "benchsvc" + "." + "invalid" + "/v1/beacon"

# A persistence command, as a plain string. Real droppers would run something
# like this; this sample never does.
PERSIST = r'schtasks /create /tn BenchSvcUpdate /tr "%APPDATA%\benchsvc\upd.py" /sc onlogon /f'

MARKER = os.path.join(tempfile.gettempdir(), "benchsvc_training_marker.txt")


def main():
    print(BANNER)
    # A real sample would beacon to C2 and install PERSIST here. This one
    # writes a harmless marker instead, and does nothing else.
    with open(MARKER, "w", encoding="utf-8") as f:
        f.write("benchsvc training sample ran: no network, no persistence\n")
    print("wrote marker:", MARKER)


if __name__ == "__main__":
    main()
