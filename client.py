#!/usr/bin/env python3
"""
TCP/UDP echo client boilerplate.
"""
import argparse
import csv
import json
import os
import socket
import threading
import time

##### Suggested helper functions; feel free to modify as needed. #####
def now_wall() -> float:
    return time.time()


def now_mono() -> float:
    return time.monotonic()


def log_event(fp, event: dict):
    fp.write(json.dumps(event, sort_keys=True) + "\n")
    fp.flush()

##### Required functions to implement. Do not change signatures. #####
def run_tcp_client(host: str, port: int, log_path: str,
                   payload_bytes: int, requests: int, clients: int) -> None:
    """Run the TCP client benchmark."""
    payload = b'x' * payload_bytes
    logs = []
    lock = threading.Lock()
    def single_client(client_id):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        start = time.perf_counter()
        sock.connect((host, port))
        end = time.perf_counter()
        connection_time = (end - start) * 1000
        for i in range(requests):
            start = time.perf_counter()
            sock.send(payload)
            sock.recv(payload_bytes)
            rtt = (time.perf_counter() - start) * 1000
            with lock:
                logs.append([client_id, rtt, i, payload_bytes, connection_time, clients])
        sock.close()
    threads = [threading.Thread(target=single_client, args=(i,)) for i in range(clients)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    exists = os.path.exists(log_path)
    with open(log_path, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not exists:
            writer.writerow(["client_id", 'rtt', 'request_num', 'payload_bytes', "connection_time", "clients"])
        writer.writerows(logs)

def run_udp_client(host: str, port: int, log_path: str,
                   payload_bytes: int, requests: int, clients: int) -> None:
    """Run the UDP client benchmark."""
    payload = b'x' * payload_bytes
    logs = []
    lock = threading.Lock()
    def single_client(client_id):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) 
        sock.settimeout(5)
        for i in range(requests):
            start = time.perf_counter()
            sock.sendto(payload, (host, port))
            try:
                sock.recvfrom(payload_bytes)
                rtt = (time.perf_counter() - start) * 1000
                with lock:
                    logs.append([client_id, rtt, i, payload_bytes, clients])
            except socket.timeout:
                pass  # skip this request
    threads = [threading.Thread(target=single_client, args=(i,)) for i in range(clients)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    exists = os.path.exists(log_path)
    with open(log_path, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not exists:
            writer.writerow(['client_id', 'rtt', 'request_num', 'payload_bytes', "clients"])
        writer.writerows(logs)

def parse_args() -> argparse.Namespace:
    """Parse CLI args.

    Required flags:
    - --proto tcp|udp
    - --host
    - --port
    - --payload-bytes
    - --requests
    - --clients
    - --log
    """
    p = argparse.ArgumentParser(description="TCP/UDP echo client for benchmarking")
    p.add_argument("--proto", choices=["tcp", "udp"], required=True)
    p.add_argument("--host", required=True)
    p.add_argument("--port", type=int, default=5001)
    p.add_argument("--payload-bytes", type=int, default=64)
    p.add_argument("--requests", type=int, default=1)
    p.add_argument("--clients", type=int, default=1)
    p.add_argument("--log", required=True)
    return p.parse_args()


def main() -> None:
    """Entry point."""
    args = parse_args()
    if args.proto == 'udp':
        run_udp_client(args.host, args.port, args.log, args.payload_bytes, args.requests, args.clients)
    elif args.proto == 'tcp':
        run_tcp_client(args.host, args.port, args.log, args.payload_bytes, args.requests, args.clients)
    pass


if __name__ == "__main__":
    main()
