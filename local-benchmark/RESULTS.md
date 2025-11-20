# Daft vs Ray Data Benchmark Results

## Local Benchmark Comparison

### Test Configuration
- **Dataset**: 20 sample PDF documents (3-10 pages each)
- **Model**: sentence-transformers/all-MiniLM-L6-v2 (384-dimensional embeddings)
- **Hardware**: Local machine, CPU-only (no GPU)
- **Versions**:
  - Daft: 0.6.8
  - Ray: 2.51.1
  - Python: 3.9.21

### Performance Results

| Framework | Runtime (seconds) | Runtime (minutes) | Relative Performance |
|-----------|------------------|-------------------|---------------------|
| **Daft** | 7.38 | 0.12 | **Baseline** |
| **Ray Data** | 8.90 | 0.15 | 1.21x slower |

### Key Observations

1. **Local Performance**:
   - Daft was **~17% faster** than Ray Data on this small local dataset
   - Both frameworks completed the task in under 10 seconds

2. **Framework Overhead**:
   - Ray Data showed more verbose progress reporting and status updates
   - Daft had simpler, more streamlined execution flow

3. **Model Loading**:
   - Both frameworks needed to download the sentence-transformers model
   - Model was cached after first use

### Official Benchmark Results (for reference)

**Cloud Infrastructure** (8 GPU nodes, 10,000 PDFs):

| Framework | Runtime |
|-----------|---------|
| Daft | 1m 54s |
| Ray Data | 14m 32s |
| Spark | 8m 4s |

In the official benchmarks on cloud infrastructure with GPUs:
- Daft was **7.6x faster** than Ray Data
- Daft was **4.2x faster** than Spark

### Analysis

#### Why Different Results?

The local benchmark shows much smaller performance differences compared to the official cloud benchmarks because:

1. **Scale Matters**:
   - Local: 20 PDFs vs Official: 10,000 PDFs
   - Small datasets don't show the full optimization benefits of either framework

2. **CPU vs GPU**:
   - Local benchmarks used CPU only
   - Cloud benchmarks used 8 GPU nodes with distributed processing
   - Daft's optimizations likely shine more with GPU acceleration

3. **Distributed Processing**:
   - Local: Single machine
   - Cloud: Distributed across 8 nodes
   - Daft's query optimization and execution engine is designed for distributed workloads

4. **Network and I/O**:
   - Local: Reading from local filesystem
   - Cloud: Reading from S3, distributed data transfer
   - Different I/O patterns affect framework overhead differently

### Conclusions

1. **Both frameworks work well** for small local workloads
2. **Daft maintains a slight edge** even on small datasets
3. **The real differences emerge at scale** with GPUs and distributed processing
4. **For production ML workloads**, Daft's claimed 7.6x advantage over Ray Data in the official benchmarks is significant

### Recommendations

- **For small local jobs (< 100 files)**: Either framework is fine, marginal differences
- **For large-scale production (1000s+ files)**: Daft shows significant performance advantages
- **With GPU acceleration**: Daft's optimizations provide larger benefits
- **For distributed workloads**: Daft's query optimizer and execution engine excel

## Technical Differences

### Daft Advantages:
- More efficient query optimization
- Better GPU utilization
- Cleaner API for distributed actor pools
- Lower framework overhead

### Ray Data Advantages:
- More mature ecosystem integration
- Better progress reporting and observability
- More flexible resource management options
- Stronger integration with broader Ray ecosystem

## Files Generated

- `test_pdfs/`: 20 sample PDF documents
- `output/daft_results/`: Daft benchmark output (parquet)
- `output/ray_results/`: Ray Data benchmark output (parquet)
- `daft_benchmark.py`: Daft implementation
- `ray_benchmark.py`: Ray Data implementation
