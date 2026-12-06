#!/bin/sh
# Build ../../bin/benchsync with PyInstaller (Linux x86-64). PyInstaller can't
# cross-compile: run this on Windows (with `;` in --add-data) for an .exe.
#   python -m venv .venv && . .venv/bin/activate && pip install pyinstaller==6.11.1
set -e
cd "$(dirname "$0")"
pyinstaller --clean --noconfirm --onefile --strip --name benchsync \
    --add-data "benchsync/defaults.ini:benchsync" \
    --exclude-module tkinter --exclude-module unittest --exclude-module pydoc \
    benchsync_cli.py
mkdir -p ../../bin
cp dist/benchsync ../../bin/benchsync
rm -rf build dist benchsync.spec
