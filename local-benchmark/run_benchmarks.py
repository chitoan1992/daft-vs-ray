"""Run benchmarks multiple times and calculate statistics."""
import subprocess
import re
import statistics
import json

def run_benchmark(script_name, num_runs=3):
    """Run a benchmark script multiple times and extract runtime."""
    runtimes = []

    for i in range(num_runs):
        print(f"\nRunning {script_name} - Trial {i+1}/{num_runs}...")

        # Set environment to bypass proxy issues
        import os
        env = os.environ.copy()
        env['NO_PROXY'] = '*'
        env['no_proxy'] = '*'

        result = subprocess.run(
            ['python3', script_name],
            capture_output=True,
            text=True,
            timeout=600,
            env=env
        )

        # Extract runtime from output
        output = result.stdout + result.stderr

        # Look for "Runtime: X.XX seconds"
        match = re.search(r'Runtime:\s+([\d.]+)\s+seconds', output)

        if match:
            runtime = float(match.group(1))
            runtimes.append(runtime)
            print(f"  → Runtime: {runtime:.2f} seconds")
        else:
            print(f"  → ERROR: Could not extract runtime")
            print(f"Output: {output[-500:]}")  # Last 500 chars

    return runtimes


def main():
    print("=" * 70)
    print("BENCHMARK SUITE - 3 Trials Each")
    print("=" * 70)

    # Run Daft benchmarks
    print("\n" + "=" * 70)
    print("DAFT BENCHMARKS")
    print("=" * 70)
    daft_times = run_benchmark('daft_benchmark.py', num_runs=3)

    # Run Ray benchmarks
    print("\n" + "=" * 70)
    print("RAY DATA BENCHMARKS")
    print("=" * 70)
    ray_times = run_benchmark('ray_benchmark.py', num_runs=3)

    # Calculate statistics
    print("\n" + "=" * 70)
    print("RESULTS SUMMARY")
    print("=" * 70)

    results = {
        'daft': {
            'times': daft_times,
            'mean': statistics.mean(daft_times) if daft_times else 0,
            'stdev': statistics.stdev(daft_times) if len(daft_times) > 1 else 0,
            'min': min(daft_times) if daft_times else 0,
            'max': max(daft_times) if daft_times else 0,
        },
        'ray': {
            'times': ray_times,
            'mean': statistics.mean(ray_times) if ray_times else 0,
            'stdev': statistics.stdev(ray_times) if len(ray_times) > 1 else 0,
            'min': min(ray_times) if ray_times else 0,
            'max': max(ray_times) if ray_times else 0,
        }
    }

    print(f"\nDaft Results:")
    print(f"  Individual runs: {[f'{t:.2f}s' for t in daft_times]}")
    print(f"  Mean: {results['daft']['mean']:.2f}s")
    print(f"  Std Dev: {results['daft']['stdev']:.2f}s")
    print(f"  Range: {results['daft']['min']:.2f}s - {results['daft']['max']:.2f}s")

    print(f"\nRay Data Results:")
    print(f"  Individual runs: {[f'{t:.2f}s' for t in ray_times]}")
    print(f"  Mean: {results['ray']['mean']:.2f}s")
    print(f"  Std Dev: {results['ray']['stdev']:.2f}s")
    print(f"  Range: {results['ray']['min']:.2f}s - {results['ray']['max']:.2f}s")

    # Calculate speedup
    if results['daft']['mean'] > 0 and results['ray']['mean'] > 0:
        speedup = results['ray']['mean'] / results['daft']['mean']
        print(f"\nSpeedup:")
        if speedup > 1:
            print(f"  Daft is {speedup:.2f}x faster than Ray Data")
        else:
            print(f"  Ray Data is {1/speedup:.2f}x faster than Daft")

    # Save results
    with open('benchmark_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n✓ Results saved to benchmark_results.json")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
