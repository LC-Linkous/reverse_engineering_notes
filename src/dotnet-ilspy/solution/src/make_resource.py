"""
Make Resources/cloud.bin: the app's cloud settings, AES-128-CBC encrypted
with a key derived from the app's version, IV first. Needs `cryptography`.

    python make_resource.py
"""
import hashlib
import os

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

VERSION = "3.2.1"
TEXT = (
    "endpoint=https://telemetry.benchscope.invalid/v2/upload\n"
    "api_key=bsk_live_7Qm2xV9pL4tR8wZ1cN6hJ3eK\n"
    "interval_min=15\n"
    "# TODO(mk): rotate this key before 3.3, it's the same one the 3.0 beta used\n"
)

key = hashlib.sha256(f"BenchScope-{VERSION}".encode()).digest()[:16]
iv = bytes.fromhex("6a1f0c9e44b27d58e3a90b1c5f726d04")
padder = padding.PKCS7(128).padder()
data = padder.update(TEXT.encode()) + padder.finalize()
enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
out = iv + enc.update(data) + enc.finalize()
here = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(here, "Resources"), exist_ok=True)
with open(os.path.join(here, "Resources", "cloud.bin"), "wb") as f:
    f.write(out)
print(f"Wrote Resources/cloud.bin ({len(out)} bytes)")
