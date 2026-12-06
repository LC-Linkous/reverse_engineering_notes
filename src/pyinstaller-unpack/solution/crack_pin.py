"""
crack_pin.py: find the maintenance PIN from the hash stored in maint.pyc.

    python solution/crack_pin.py

A six-digit PIN is only a million possibilities. Hashing each one takes
about a second in Python.
"""
import hashlib

SALT = "benchsync:"
TARGET = "c23001490bc263e3df1861915fb0a9bab426560f2810117e6ebff6796e536822"

for n in range(1_000_000):
    pin = f"{n:06d}"
    if hashlib.sha256((SALT + pin).encode()).hexdigest() == TARGET:
        print(f"PIN: {pin}")
        break
else:
    print("not found")
