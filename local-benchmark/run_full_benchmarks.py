"""Run comprehensive benchmarks across CPU/GPU and concurrency levels."""
import subprocess
import re
import statistics
import json
import os
from collections import defaultdict

def run_benchmark(script_name, concurrency, num_runs=3):
    """Run a benchmark script multiple times with specific concurrency."""
    runtimes = []

    script_label = "Daft" if "daft" in script_name else "Ray Data"
    device_label = "GPU" if "gpu" in script_name else "CPU"

    for i in range(num_runs):
        print(f"\n  Trial {i+1}/{num_runs}...", end=" ", flush=True)

        # Set environment to bypass proxy issues
        env = os.environ.copy()
        env['NO_PROXY'] = '*'
        env['no_proxy'] = '*'

        result = subprocess.run(
            ['python3', script_name, str(concurrency)],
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
            print(f"{runtime:.2f}s", flush=True)
        else:
            print("ERROR", flush=True)
            if "Traceback" in output:
                error_lines = [line for line in output.split('\n') if 'Error' in line or 'Exception' in line]
                print(f"    Error: {error_lines[-1] if error_lines else 'Unknown error'}")

    return runtimes


def calculate_stats(times):
    """Calculate statistics for a list of times."""
    if not times:
        return {'mean': 0, 'stdev': 0, 'min': 0, 'max': 0, 'times': []}

    return {
        'times': times,
        'mean': statistics.mean(times),
        'stdev': statistics.stdev(times) if len(times) > 1 else 0,
        'min': min(times),
        'max': max(times),
    }


def main():
    print("=" * 70)
    print("COMPREHENSIVE BENCHMARK SUITE")
    print("Testing: CPU vs GPU, Low vs High Concurrency")
    print("3 trials each configuration")
    print("=" * 70)

    # Test configurations
    configs = [
        ('CPU', 'daft_benchmark.py', [1]),
        ('CPU', 'ray_benchmark.py', [1]),
        ('GPU', 'daft_benchmark_gpu.py', [1, 4, 8]),
        ('GPU', 'ray_benchmark_gpu.py', [1, 4, 8]),
    ]

    all_results = defaultdict(dict)

    for device, script, concurrency_levels in configs:
        framework = "Daft" if "daft" in script else "Ray"

        print(f"\n{'=' * 70}")
        print(f"{framework} - {device}")
        print('=' * 70)

        for concurrency in concurrency_levels:
            print(f"\n{framework} {device} (Concurrency={concurrency}):")

            times = run_benchmark(script, concurrency, num_runs=3)
            stats = calculate_stats(times)

            # Store results
            key = f"{framework}_{device}_conc{concurrency}"
            all_results[device][key] = stats

            if stats['mean'] > 0:
                print(f"  → Mean: {stats['mean']:.2f}s ± {stats['stdev']:.2f}s")
            else:
                print(f"  → Failed to complete")

    # Print summary
    print("\n" + "=" * 70)
    print("SUMMARY OF RESULTS")
    print("=" * 70)

    for device in ['CPU', 'GPU']:
        print(f"\n{device} Results:")
        print("-" * 70)

        results_for_device = all_results[device]

        if not results_for_device:
            print("  No results")
            continue

        # Group by framework
        for framework in ['Daft', 'Ray']:
            framework_results = {k: v for k, v in results_for_device.items() if framework in k}

            if not framework_results:
                continue

            print(f"\n  {framework}:")
            for key, stats in sorted(framework_results.items()):
                conc = key.split('conc')[1]
                if stats['mean'] > 0:
                    print(f"    Concurrency {conc}: {stats['mean']:.2f}s ± {stats['stdev']:.2f}s  {stats['times']}")

    # Calculate speedups
    print("\n" + "=" * 70)
    print("SPEEDUP ANALYSIS")
    print("=" * 70)

    # CPU comparison
    if 'Daft_CPU_conc1' in all_results['CPU'] and 'Ray_CPU_conc1' in all_results['CPU']:
        daft_cpu = all_results['CPU']['Daft_CPU_conc1']['mean']
        ray_cpu = all_results['CPU']['Ray_CPU_conc1']['mean']
        if daft_cpu > 0 and ray_cpu > 0:
            speedup = ray_cpu / daft_cpu
            print(f"\nCPU (Concurrency=1):")
            if speedup > 1:
                print(f"  Daft is {speedup:.2f}x faster than Ray Data")
            else:
                print(f"  Ray Data is {1/speedup:.2f}x faster than Daft")

    # GPU comparisons
    for conc in [1, 4, 8]:
        daft_key = f'Daft_GPU_conc{conc}'
        ray_key = f'Ray_GPU_conc{conc}'

        if daft_key in all_results['GPU'] and ray_key in all_results['GPU']:
            daft_time = all_results['GPU'][daft_key]['mean']
            ray_time = all_results['GPU'][ray_key]['mean']

            if daft_time > 0 and ray_time > 0:
                speedup = ray_time / daft_time
                print(f"\nGPU (Concurrency={conc}):")
                if speedup > 1:
                    print(f"  Daft is {speedup:.2f}x faster than Ray Data")
                else:
                    print(f"  Ray Data is {1/speedup:.2f}x faster than Daft")

    # GPU vs CPU for each framework
    print("\n" + "=" * 70)
    print("GPU vs CPU SPEEDUP")
    print("=" * 70)

    for framework in ['Daft', 'Ray']:
        cpu_key = f'{framework}_CPU_conc1'
        if cpu_key in all_results['CPU']:
            cpu_time = all_results['CPU'][cpu_key]['mean']

            print(f"\n{framework}:")
            for conc in [1, 4, 8]:
                gpu_key = f'{framework}_GPU_conc{conc}'
                if gpu_key in all_results['GPU']:
                    gpu_time = all_results['GPU'][gpu_key]['mean']

                    if cpu_time > 0 and gpu_time > 0:
                        speedup = cpu_time / gpu_time
                        if speedup > 1:
                            print(f"  Conc={conc}: GPU is {speedup:.2f}x faster than CPU")
                        else:
                            print(f"  Conc={conc}: CPU is {1/speedup:.2f}x faster than GPU")

    # Save results
    with open('full_benchmark_results.json', 'w') as f:
        json.dump(dict(all_results), f, indent=2)
    print(f"\n✓ Results saved to full_benchmark_results.json")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
