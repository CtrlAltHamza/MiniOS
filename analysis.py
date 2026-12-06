from pathlib import Path
import math
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def confidence(series):
    # CLO3: Student t 95% interval for 10 independent seeds (df=9).
    # For more seeds, use 2.262 as a conservative critical value.
    return 2.262 * series.std(ddof=1) / math.sqrt(len(series))


def plot_metric(data, metric, ylabel, filename):
    # CLO3: visualize mean performance across workloads, including sampling variation.
    grouped = data.groupby(['workload', 'policy'])[metric]
    means = grouped.mean().unstack()
    errors = grouped.agg(confidence).unstack()
    ax = means.plot.bar(yerr=errors, capsize=2, figsize=(12, 5))
    ax.set_title(ylabel + ' by workload and policy (95% CI)')
    ax.set_xlabel('Workload')
    ax.set_ylabel(ylabel)
    ax.legend(title='Policy', fontsize=8)
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(filename, dpi=160)
    plt.close()


def rr_plot(data, path):
    # CLO3: observe the Round Robin trade-off between waiting and context switches.
    rr = data[data.algo == 'rr'].groupby(['workload', 'quantum'])[['avg_wt','switches']].mean()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for kind in rr.index.get_level_values(0).unique():
        group = rr.loc[kind]
        axes[0].plot(group.index, group.avg_wt, marker='o', label=kind)
        axes[1].plot(group.index, group.switches, marker='o', label=kind)
    for ax, title, ylabel in zip(axes, ['Quantum vs waiting time', 'Quantum vs switches'],
                                ['Average waiting time (ticks)', 'Context switches (count)']):
        ax.set_title(title)
        ax.set_xlabel('Quantum (ticks)')
        ax.set_ylabel(ylabel)
        ax.set_xticks([1,2,4,8,16])
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    data = pd.read_csv('results/bench.csv')
    data['policy'] = data.apply(lambda r: f'rr-{r.quantum}' if r.algo == 'rr' else r.algo, axis=1)
    folder = Path('results/plots')
    folder.mkdir(parents=True, exist_ok=True)
    plot_metric(data, 'avg_wt', 'Average waiting time (ticks)', folder/'waiting.png')
    rr_plot(data, folder/'rr_quantum.png')
    plot_metric(data, 'avg_rt', 'Average response time (ticks)', folder/'response.png')
    print(data.groupby(['workload','policy'])[['avg_wt','avg_rt','avg_tat','switches']].mean().round(2).to_string())
    print('Plots saved to results/plots')


if __name__ == '__main__':
    main()
