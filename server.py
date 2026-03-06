#!/usr/bin/env python3
"""
TCP/UDP echo server boilerplate.
"""

import argparse
import json
import os
import threading
import time
import socket
import csv

##### Suggested helper functions; feel free to modify as needed. #####
def now_wall() -> float:
    return time.time()


def now_mono() -> float:
    return time.monotonic()


def log_event(fp, event: dict):
    fp.write(json.dumps(event, sort_keys=True) + "\n")
    fp.flush()

##### Required functions to implement. Do not change signatures. #####
def run_tcp_server(bind: str, port: int, log_path: str,
                   payload_bytes: int, requests: int, clients: int) -> None:
    """Run the TCP server benchmark."""
    clientCnt = 0
    logs = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((bind, port))
    sock.listen()
    lock = threading.Lock()
    threads = []
    def handle_tcp_client(conn, sender_addr):
        for i in range(requests):
            data = conn.recv(payload_bytes)
            timestamp = time.time()
            with lock:
                logs.append([sender_addr[0], sender_addr[1], timestamp, i, payload_bytes, clients])
            conn.send(data) 
        conn.close()
    while(clientCnt < clients):
        conn, sender_addr = sock.accept()
        thread = threading.Thread(target=handle_tcp_client, args=(conn, sender_addr))
        thread.start()
        threads.append(thread)
        clientCnt+=1
    for t in threads:
        t.join()        
    exists = os.path.exists(log_path)
    with open(log_path, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not exists:
            writer.writerow(['sender_ip', 'sender_port', 'timestamp', 'request_num', 'payload_bytes', 'clients'])
        writer.writerows(logs)
    sock.close()

def run_udp_server(bind: str, port: int, log_path: str,
                   payload_bytes: int, requests: int, clients: int) -> None:
    """Run the UDP server benchmark."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((bind, port))
    sock.settimeout(5)  # set once outside loop
    totalRequestsExpected = requests * clients
    logs = []
    for i in range(totalRequestsExpected):
        try:                                    # inside loop
            data, sender_addr = sock.recvfrom(payload_bytes)
            timestamp = time.time()
            logs.append([sender_addr[0], sender_addr[1], timestamp, i, payload_bytes, clients])
            sock.sendto(data, sender_addr)
        except socket.timeout:
            break  # no more datagrams arriving, exit early
    sock.close()
    exists = os.path.exists(log_path)
    with open(log_path, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not exists:
            writer.writerow(['sender_ip', 'sender_port', 'timestamp', 'request_num', 'payload_bytes', 'clients'])
        writer.writerows(logs)

def parse_args() -> argparse.Namespace:
    """Parse CLI args.

    Required flags:
    - --proto tcp|udp
    - --bind
    - --port
    - --payload-bytes
    - --requests
    - --clients
    - --log
    """
    p = argparse.ArgumentParser(description="TCP/UDP echo server for benchmarking")
    p.add_argument("--proto", choices=["tcp", "udp"], required=True)
    p.add_argument("--bind", default="0.0.0.0")
    p.add_argument("--port", type=int, default=5001)
    p.add_argument("--payload-bytes", type=int, default=1)
    p.add_argument("--requests", type=int, default=1)
    p.add_argument("--clients", type=int, default=1)
    p.add_argument("--log", required=True)
    return p.parse_args()


def main() -> None:
    """Entry point."""
    args = parse_args()
    if args.proto == 'udp':
        run_udp_server(args.bind, args.port, args.log, args.payload_bytes, args.requests, args.clients)
    elif args.proto == 'tcp':
        run_tcp_server(args.bind, args.port, args.log, args.payload_bytes, args.requests, args.clients)


if __name__ == "__main__":
    main()
