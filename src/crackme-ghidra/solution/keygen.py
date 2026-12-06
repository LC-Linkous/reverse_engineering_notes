"""
Key generator for level 3.

Valid keys are NNNN-NNNN where, with A the first group and B the second,
A >= 1000 and B == (A * 7 + 1337) % 10000.

    python keygen.py           # one random valid key
    python keygen.py 4821      # the key for a chosen first group
    python keygen.py --all     # count every valid key
"""

import random
import sys


def key_for(a: int) -> str:
    if not 1000 <= a <= 9999:
        raise ValueError("first group must be 1000-9999")
    return f"{a:04d}-{(a * 7 + 1337) % 10000:04d}"


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        print(f"{9000} valid keys, one for each first group 1000-9999")
    elif len(sys.argv) > 1:
        print(key_for(int(sys.argv[1])))
    else:
        print(key_for(random.randint(1000, 9999)))


if __name__ == "__main__":
    main()
