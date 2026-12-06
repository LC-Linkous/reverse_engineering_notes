"""
decrypt_resource.py: decrypt the cloud.bin resource saved out of
BenchScope.dll, the same way CloudConfig.Load does. Needs `cryptography`.

    python solution/decrypt_resource.py BenchScope.Resources.cloud.bin
    python solution/decrypt_resource.py cloud.bin --version 3.2.1
"""
import argparse
import hashlib

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--version", default="3.2.1", help="The app version the key is derived from. Default: 3.2.1")
a = ap.parse_args()
data = open(a.file, "rb").read()
key = hashlib.sha256(f"BenchScope-{a.version}".encode()).digest()[:16]
dec = Cipher(algorithms.AES(key), modes.CBC(data[:16])).decryptor()
plain = dec.update(data[16:]) + dec.finalize()
unpad = padding.PKCS7(128).unpadder()
print((unpad.update(plain) + unpad.finalize()).decode())
