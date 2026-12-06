import base64
import configparser
import os
import sys

API_URL = "https://api.benchsync.invalid/v1/readings"
# Not in plain text, so it doesn't show up in a quick look at the binary.
_TOKEN_BLOB = "UG43THI0V3g5UW0yVHY4S19kb3JwX3lzYg=="


def api_token():
    return base64.b64decode(_TOKEN_BLOB).decode()[::-1]


def bundle_dir():
    # When frozen by PyInstaller, data files are unpacked under sys._MEIPASS.
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_defaults():
    cp = configparser.ConfigParser()
    cp.read(os.path.join(bundle_dir(), "benchsync", "defaults.ini"))
    return cp
