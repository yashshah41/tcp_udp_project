import os
import time
import datetime
import paramiko
from pathlib import Path

NETID       = open("netid.txt").read().strip()
PASSWORD    = open("password.txt").read().strip()
SERVER_HOST = "ilab1.cs.rutgers.edu"
CLIENT_HOST = "ilab2.cs.rutgers.edu"
LOCAL_DIR   = "."
REMOTE_DIR  = f"/common/home/{NETID}/tcp_udp_benchmark"
PORT        = 8000

CONNECTIONS = [1, 10, 100, 1000]
PAYLOADS    = [64, 512, 1024, 4096, 8192]
REQUESTS    = 100

def connect(host):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(host, username=NETID, password=PASSWORD)
    return client


def run(client, cmd, blocking=True):
    _, stdout, stderr = client.exec_command(cmd)
    if blocking:
        stdout.channel.recv_exit_status()
        out = stdout.read().decode().strip()
        err = stderr.read().decode().strip()
        if err:
            print(f"    STDERR: {err}")
        return out


def copy_files(host):
    client = connect(host)
    sftp = client.open_sftp()
    run(client, f"mkdir -p {REMOTE_DIR}/results {REMOTE_DIR}/plots")
    for local_path in Path(LOCAL_DIR).rglob("*"):
        if local_path.is_file():
            relative = local_path.relative_to(LOCAL_DIR)
            remote_path = f"{REMOTE_DIR}/{relative}"
            run(client, f"mkdir -p {str(Path(remote_path).parent)}")
            sftp.put(str(local_path), remote_path)
    sftp.close()
    client.close()


def download_folder(host, remote_dir, local_dir):
    client = connect(host)
    sftp = client.open_sftp()
    os.makedirs(local_dir, exist_ok=True)

    def recurse(remote, local):
        os.makedirs(local, exist_ok=True)
        for item in sftp.listdir_attr(remote):
            rp = f"{remote}/{item.filename}"
            lp = os.path.join(local, item.filename)
            if item.st_mode & 0o40000:
                recurse(rp, lp)
            else:
                sftp.get(rp, lp)

    recurse(remote_dir, local_dir)
    sftp.close()
    client.close()

def main():
    total = len(CONNECTIONS) * len(PAYLOADS) * 2
    done  = 0

    print("Copying files to server and client...")
    copy_files(SERVER_HOST)
    copy_files(CLIENT_HOST)

    s = connect(SERVER_HOST)
    SERVER_IP = run(s, "hostname -I | awk '{print $1}'")
    run(s, f"rm -f {REMOTE_DIR}/results/tcp_server.csv {REMOTE_DIR}/results/udp_server.csv")
    s.close()

    c = connect(CLIENT_HOST)
    run(c, f"rm -f {REMOTE_DIR}/results/tcp_client.csv {REMOTE_DIR}/results/udp_client.csv")
    c.close()

    print(f"Server IP: {SERVER_IP}")
    print(f"Running {total} experiments...")

    for conn_count in CONNECTIONS:
        for payload in PAYLOADS:
            for proto in ["tcp", "udp"]:
                done += 1
                print(f"  [{done:02d}/{total}] {proto.upper()} clients={conn_count} payload={payload}B", end=" ", flush=True)

                server_ssh = connect(SERVER_HOST)
                client_ssh = connect(CLIENT_HOST)

                try:
                    # Start server in background
                    run(server_ssh, (
                        f"cd {REMOTE_DIR} && nohup python3 server.py "
                        f"--proto {proto} --bind 0.0.0.0 --port {PORT} "
                        f"--payload-bytes {payload} --requests {REQUESTS} --clients {conn_count} "
                        f"--log results/{proto}_server.csv > /tmp/server.log 2>&1 &"
                    ), blocking=False)

                    time.sleep(0.5)

                    run(client_ssh, (
                        f"cd {REMOTE_DIR} && python3 client.py "
                        f"--proto {proto} --host {SERVER_IP} --port {PORT} "
                        f"--payload-bytes {payload} --requests {REQUESTS} --clients {conn_count} "
                        f"--log results/{proto}_client.csv"
                    ), blocking=True)
                    print(" Completed")
                except Exception as e:
                    print(f" Failed ({e})")
                finally:
                    server_ssh.close()
                    client_ssh.close()

    print("Generating plots...")
    c = connect(CLIENT_HOST)
    run(c, "pip install pandas matplotlib --quiet --break-system-packages")
    run(c, f"cd {REMOTE_DIR} && python3 plot_results.py")
    c.close()

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output = f"../results_{timestamp}"
    download_folder(CLIENT_HOST, f"{REMOTE_DIR}/results", "./results")
    download_folder(CLIENT_HOST, f"{REMOTE_DIR}/plots",   "./plots")

    print(f"Results in {output}/")


if __name__ == "__main__":
    main()