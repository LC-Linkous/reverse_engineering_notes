"""
Record one real TLS 1.3 HTTPS exchange on the loopback interface, with its
session keys, as raw material for make_pcapng.py.

Run as root on Linux (tcpdump needs capture rights):
    sudo python capture_tls.py

Writes source/tls_raw.pcap and source/tls_keylog.txt. The camera's request
and the cloud's reply are made up; the TLS is real.
"""

import json
import os
import socket
import ssl
import subprocess
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "source")
PORT = 8443

REQUEST_BODY = json.dumps({
    "serial": "EC2-78578",
    "model": "ExampleCam200",
    "firmware": "1.4.2",
    "api_key": "ECK-EXAMPLE-4f2a9c7e1d8b6035",
}, separators=(",", ":"))

RESPONSE_BODY = json.dumps({"error": "api_key_revoked",
                            "detail": "This key was revoked on 2025-11-03. Re-provision the device."},
                           separators=(",", ":"))


def make_cert(tmp):
    key, crt = os.path.join(tmp, "k.pem"), os.path.join(tmp, "c.pem")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                    "-nodes", "-days", "3650", "-subj", "/CN=cloud.examplecam.example/O=ExampleCam (example)",
                    "-addext", "subjectAltName=DNS:cloud.examplecam.example",
                    "-keyout", key, "-out", crt], check=True, capture_output=True)
    return key, crt


def server(ctx, ready):
    with socket.create_server(("127.0.0.1", PORT)) as s:
        ready.set()
        conn, _ = s.accept()
        with ctx.wrap_socket(conn, server_side=True) as tls:
            data = b""
            while b"\r\n\r\n" not in data:
                data += tls.recv(4096)
            head, body = data.split(b"\r\n\r\n", 1)
            length = int([l for l in head.split(b"\r\n") if l.lower().startswith(b"content-length")][0].split(b":")[1])
            while len(body) < length:
                body += tls.recv(4096)
            resp = RESPONSE_BODY.encode()
            tls.sendall(b"HTTP/1.1 401 Unauthorized\r\nServer: benchcloud/2.1\r\n"
                        b"Content-Type: application/json\r\nContent-Length: " + str(len(resp)).encode() +
                        b"\r\nConnection: close\r\n\r\n" + resp)
            try:
                tls.unwrap()
            except (ssl.SSLError, OSError):
                pass


def main():
    os.makedirs(OUT, exist_ok=True)
    keylog = os.path.join(OUT, "tls_keylog.txt")
    pcap = os.path.join(OUT, "tls_raw.pcap")
    for f in (keylog, pcap):
        if os.path.exists(f):
            os.remove(f)
    with tempfile.TemporaryDirectory() as tmp:
        key, crt = make_cert(tmp)
        sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        sctx.minimum_version = ssl.TLSVersion.TLSv1_3
        sctx.load_cert_chain(crt, key)
        cctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        cctx.load_verify_locations(crt)
        cctx.keylog_filename = keylog

        dump = subprocess.Popen(["tcpdump", "-i", "lo", "-U", "-w", pcap, f"tcp port {PORT}"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        ready = threading.Event()
        t = threading.Thread(target=server, args=(sctx, ready), daemon=True)
        t.start()
        ready.wait()
        with socket.create_connection(("127.0.0.1", PORT)) as raw:
            with cctx.wrap_socket(raw, server_hostname="cloud.examplecam.example") as tls:
                body = REQUEST_BODY.encode()
                tls.sendall(b"POST /api/v1/register HTTP/1.1\r\nHost: cloud.examplecam.example\r\n"
                            b"User-Agent: examplecamd/1.4.2\r\nContent-Type: application/json\r\n"
                            b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
                reply = b""
                while True:
                    chunk = tls.recv(4096)
                    if not chunk:
                        break
                    reply += chunk
        t.join(5)
        time.sleep(1)
        dump.terminate()
        dump.wait()
    print(reply.decode(errors="replace").splitlines()[0])
    print(f"Wrote {pcap} and {keylog}")


if __name__ == "__main__":
    main()
