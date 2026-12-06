import hashlib

_SALT = "benchsync:"
_PIN_HASH = "c23001490bc263e3df1861915fb0a9bab426560f2810117e6ebff6796e536822"


def check_pin(pin):
    return hashlib.sha256((_SALT + pin).encode()).hexdigest() == _PIN_HASH


def run(pin):
    if not (len(pin) == 6 and pin.isdigit() and check_pin(pin)):
        print("Maintenance mode: wrong PIN.")
        return 1
    print("Maintenance mode unlocked.")
    print("  - upload queue cleared")
    print("  - device registrations reset")
    return 0
