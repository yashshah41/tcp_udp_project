import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

os.makedirs('plots', exist_ok=True)

tcp = pd.read_csv('results/tcp_client.csv')
udp = pd.read_csv('results/udp_client.csv')

tcp['throughput'] = (tcp['payload_bytes'] / (tcp['rtt'] / 1000)) / (1024 * 1024)
udp['throughput'] = (udp['payload_bytes'] / (udp['rtt'] / 1000)) / (1024 * 1024)

PAYLOAD_SIZES  = [64, 512, 1024, 4096, 8192]
PAYLOAD_LABELS = ['64B', '512B', '1KB', '4KB', '8KB']
CLIENT_COUNTS  = [1, 10, 100, 1000]
COLORS         = {'TCP': '#2563eb', 'UDP': '#dc2626'}

plt.rcParams.update({'figure.dpi': 150, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.alpha': 0.3})


def plot(x, tcp_y, udp_y, title, xlabel, ylabel, filename, xlog=False):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(x, tcp_y, marker='o', color=COLORS['TCP'], label='TCP', linewidth=2)
    ax.plot(x, udp_y, marker='s', color=COLORS['UDP'], label='UDP', linewidth=2)
    ax.set_title(title, fontweight='bold')
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend()
    if xlog:
        ax.set_xscale('log')
        ax.set_xticks(x)
        ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
    plt.tight_layout()
    plt.savefig(f'plots/{filename}.png', bbox_inches='tight')
    plt.close()


def plot_single(x, y, title, xlabel, ylabel, filename, color='#2563eb', xlog=False):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(x, y, marker='o', color=color, linewidth=2)
    ax.set_title(title, fontweight='bold')
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if xlog:
        ax.set_xscale('log')
        ax.set_xticks(x)
        ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
    plt.tight_layout()
    plt.savefig(f'plots/{filename}.png', bbox_inches='tight')
    plt.close()


# 1. Latency vs payload size
plot(PAYLOAD_LABELS,
     tcp.groupby('payload_bytes')['rtt'].mean().reindex(PAYLOAD_SIZES).values,
     udp.groupby('payload_bytes')['rtt'].mean().reindex(PAYLOAD_SIZES).values,
     'Average Latency vs Payload Size', 'Payload Size', 'Average RTT (ms)',
     'latency_vs_payload')

# 2. Throughput vs payload size
plot(PAYLOAD_LABELS,
     tcp.groupby('payload_bytes')['throughput'].mean().reindex(PAYLOAD_SIZES).values,
     udp.groupby('payload_bytes')['throughput'].mean().reindex(PAYLOAD_SIZES).values,
     'Average Throughput vs Payload Size', 'Payload Size', 'Throughput (MB/s)',
     'throughput_vs_payload')

# 3. Latency vs connections
plot(CLIENT_COUNTS,
     tcp.groupby('clients')['rtt'].mean().reindex(CLIENT_COUNTS).values,
     udp.groupby('clients')['rtt'].mean().reindex(CLIENT_COUNTS).values,
     'Average Latency vs Connections', 'Number of Clients (log scale)', 'Average RTT (ms)',
     'latency_vs_connections', xlog=True)

# 4. Throughput vs connections
plot(CLIENT_COUNTS,
     tcp.groupby('clients')['throughput'].mean().reindex(CLIENT_COUNTS).values,
     udp.groupby('clients')['throughput'].mean().reindex(CLIENT_COUNTS).values,
     'Average Throughput vs Connections', 'Number of Clients (log scale)', 'Throughput (MB/s)',
     'throughput_vs_connections', xlog=True)

# 5. TCP connection time vs payload size (outliers removed)
plot_single(PAYLOAD_LABELS,
            tcp.groupby('payload_bytes')['connection_time'].mean().reindex(PAYLOAD_SIZES).values,
            'TCP Connection Time vs Payload Size', 'Payload Size', 'Avg Connection Time (ms)',
            'tcp_connection_time_vs_payload')

# 6. TCP connection time vs client count (outliers removed)
plot_single([str(c) for c in CLIENT_COUNTS],
            tcp.groupby('clients')['connection_time'].mean().reindex(CLIENT_COUNTS).values,
            'TCP Connection Time vs Client Count', 'Number of Clients', 'Avg Connection Time (ms)',
            'tcp_connection_time_vs_clients')







