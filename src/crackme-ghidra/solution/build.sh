#!/bin/sh
# Rebuild the crackme binaries in ../bin from the sources in ./src.
#
# Needs gcc (Linux build) and the MinGW-w64 cross compiler (Windows build):
#   Debian/Ubuntu: sudo apt install gcc gcc-mingw-w64-x86-64
#
# -O0 keeps the code close to the source, which is easier to read in Ghidra.
# Level 3 is stripped (-s) so its function names are gone; levels 1-2 keep
# their function names but carry no debug information.
set -eu
cd "$(dirname "$0")"
OUT=../bin
mkdir -p "$OUT/linux" "$OUT/windows"

CFLAGS="-O0 -Wall -Wextra -fno-stack-protector"

for n in 1 2 3; do
    # Levels 1-2 keep function names but no debug info (MinGW adds DWARF
    # from its runtime unless told not to); level 3 is fully stripped.
    STRIP="-Wl,-S"
    [ "$n" = 3 ] && STRIP="-s"
    gcc $CFLAGS $STRIP -o "$OUT/linux/level$n" "src/level$n.c"
    x86_64-w64-mingw32-gcc $CFLAGS $STRIP -static-libgcc -o "$OUT/windows/level$n.exe" "src/level$n.c"
done

(cd "$OUT/.." && sha256sum bin/linux/level* bin/windows/level*.exe > SHA256SUMS)
echo "Built:"
ls -l "$OUT/linux" "$OUT/windows"
