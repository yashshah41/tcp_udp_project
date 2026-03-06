## Experiment setup:

Experiments were conducted across two Rutgers iLab machines: ilab1.cs.rutgers.edu (server) and ilab2.cs.rutgers.edu (client). Both machines are located on the Rutgers CS department network and communicate over a real LAN rather than loopback, providing realistic network conditions including actual propagation delay and shared network contention. The server was implemented in Python using the socket library. The TCP server spawns a dedicated thread per client connection, allowing concurrent handling of all clients. The UDP server processes datagrams sequentially in a single thread, as UDP has no connection concept. The client spawns one thread per simulated client, with all threads launching simultaneously to model true concurrent load.

To run the benchmark, fill in the netid text file w/ your netid, fill in the password w/ your netid password, and run run_benchmark.py in your terminal. 

## Test Methodology and Parameters: 

The work item is defined as a single echo round-trip: the client sends a fixed-size payload of X bytes to the server, and the server echoes it back unchanged. The client measures round-trip time (RTT) using time.perf_counter() around the send/recv pair. For TCP, connection setup time is measured separately from per-request RTT by timing the connect() call independently. Throughput is derived per request as payload_bytes / (rtt_seconds) converted to MB/s. Each experiment runs 100 requests per client. Results are appended to CSV files and aggregated across all runs for analysis. The full experiment matrix consists of 40 combinations: 5 payload sizes x 4 client counts x 2 protocols. Payload sizes of 64B, 512B, 1KB, 4KB, and 8KB were chosen based on the assignment's suggested payload sizes, spanning small control messages to medium file transfers. This range highlights how protocol overhead becomes proportionally less significant as payload grows, and where TCP's multithreaded advantage begins to dominate throughput. Client counts of 1, 10, 100, and 1000 were chosen at orders of magnitude to expose behavior from a single-client baseline through stress-level load.

## Results and Analysis:

# Latency vs Payload

![Latency vs Payload](plots/latency_vs_payload.png)

Both TCP and UDP show non-monotonic latency across payload sizes, with a dip at 512B. TCP latency is consistently lower than UDP across all payload sizes, with TCP averaging ~3-4ms vs UDP averaging ~5.4-6.2ms. The non-monotonic behavior is likely attributable to iLab network variability between experiment runs rather than a fundamental payload effect, as payload size alone should not cause latency to decrease then increase on a LAN.

# Throughput vs Payload Size

![Throughput vs Payload](plots/throughput_vs_payload.png)

Throughput increases with payload size for both protocols, as larger payloads amortize fixed per-request overhead. TCP and UDP are nearly identical at small payloads, but TCP significantly outperforms UDP at large payloads (4KB: 5.9 vs 2.0 MB/s, 8KB: 11 vs 3.9 MB/s). This divergence occurs because TCP's multithreaded server handles concurrent requests in parallel while the single-threaded UDP server becomes a bottleneck as payload processing time increases.

# Latency vs Connections

![Latency vs Connections](plots/latency_vs_connections.png)


Both protocols show increasing latency as client count grows. TCP consistently outperforms UDP at all concurrency levels, with the gap widening at higher client counts (TCP: 3.9ms vs UDP: 6.2ms at 1000 clients). This is explained by TCP's multithreaded server handling each client in parallel, while the single-threaded UDP server processes requests sequentially, causing queuing delay under load.

# Throughput vs Connections 

![Throughput vs Connections](plots/throughput_vs_connections.png)

Per-client throughput goes down as client count increases for both protocols. At 1 client, UDP starts slightly higher than TCP (~23 vs ~20 MB/s), but TCP maintains higher throughput from 10 clients onward (12.6 vs 8.1 MB/s at 10 clients, 4.5 vs 2.2 MB/s at 100 clients). This reflects TCP's per-connection isolation allowing parallel request handling, while UDP's single-threaded server serializes all requests.

# TCP Connection Overhead 


![Connection Time vs Payload](plots/tcp_connection_time_vs_payload.png)
![Connection Time vs Clients](plots/tcp_connection_time_vs_clients.png)

TCP connection time is largely independent of payload size, averaging 1.4-2.3ms across all payload sizes with no clear trend. This confirms that connection overhead is a fixed cost imposed by the three-way handshake regardless of how much data will be transferred. Connection time grows with client count, rising from ~0.25ms at 1 client to ~2ms at 1000 clients, reflecting contention on the server's accept() queue as 1000 threads simultaneously attempt to complete the TCP handshake. The significance of connection overhead is payload-dependent. At 64B, a 2ms connection setup cost is comparable to the ~4ms total RTT, meaning roughly 33% of the first request's total time is consumed just establishing the connection. At 8KB, the same 2ms overhead is a much smaller fraction of a larger total RTT, making it less impactful. This explains why TCP's per-connection overhead disproportionately hurts small-payload workloads. Applications sending many small messages over TCP benefit from connection reuse to avoid paying this cost repeatedly.

## Anomalies / notable things:

First, UDP throughput exceeded TCP at 1 client (~23 vs ~20 MB/s), which is the one case where UDP's lack of connection overhead and ACK gives it a measurable advantage. This reverses at 10+ clients where TCP's multithreaded server takes over. Second, approximately 50,000 of 100,000 expected UDP datagrams were lost at 1000 clients. This was verified by checking the line count of udp_client.csv after the run. The cause is the single-threaded UDP server's receive buffer being overwhelmed when 1000 threads flood datagrams simultaneously, the kernel drops packets that cannot be buffered fast enough. This packet loss is itself a significant finding: it demonstrates that UDP's performance advantage over TCP depends entirely on the application correctly handling reliability and concurrency, which a naive single-threaded echo server does not.