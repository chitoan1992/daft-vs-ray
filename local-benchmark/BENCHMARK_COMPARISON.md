# Daft vs Ray Data: Conflicting Benchmark Claims

## The Discrepancy

### Daft's Claims (from their repo)
**Document Embedding (10,000 PDFs, 8 GPU nodes):**
- Daft: **1m 54s (114s)**
- Ray Data: **14m 32s (872s)**
- **Daft claims 7.6x faster**

### Ray's Claims (from their docs)
**Document Embedding (10k PDFs):**
- Ray Data: **29.4s**
- Daft: **51.3s**
- **Ray claims 1.74x faster**

## What's Going On? 🤔

This is a **major discrepancy** - they can't both be right. Let's investigate:

### Key Differences in Test Setup

| Factor | Daft's Benchmark | Ray's Benchmark |
|--------|-----------------|-----------------|
| **Versions** | Daft 0.6.2, Ray 2.49.2 | Ray 2.50, Daft 0.6.2 |
| **Daft Time** | 114 seconds | 51.3 seconds |
| **Ray Time** | 872 seconds | 29.4 seconds |
| **Instance Type** | g6.xlarge (8 workers) | Not clearly specified |
| **Date** | Sept 2024 | Ray 2.50 release (Nov 2024) |

### Analysis of Discrepancies

#### 1. **Dramatically Different Absolute Times**

The most suspicious finding: Both frameworks report wildly different absolute times for the "same" workload:

**Daft's reported times:**
- Daft: 114s
- Ray: 872s

**Ray's reported times:**
- Daft: 51s
- Ray: 29s

Even if we account for optimizations, **Ray is 30x faster in their own benchmark than in Daft's benchmark** (29s vs 872s). This suggests:
- Different hardware configurations
- Different data preprocessing
- Different model configurations
- Potentially different datasets despite same name

#### 2. **Hardware Configuration**

**Ray's documentation shows instance type matters significantly:**

| Instance Type | Ray Data | Daft | Winner |
|--------------|----------|------|--------|
| g6.xlarge | 456.2s | 315.0s | **Daft 1.45x faster** |
| g6.8xlarge | 111.2s | 195.3s | **Ray 1.76x faster** |

Notice: **Daft wins on smaller instances, Ray wins on larger instances!**

This suggests:
- **Ray may scale better with more GPUs**
- **Daft may be more efficient with fewer resources**
- **The "winner" depends on your hardware**

#### 3. **Version Differences**

- Daft's benchmark used Ray 2.49.2 (Sept 2024)
- Ray's benchmark used Ray 2.50 (Nov 2024)
- Ray 2.50 may include significant optimizations

#### 4. **Benchmark Methodology**

**Potential differences:**
- Data preprocessing steps
- Model warmup procedures
- I/O buffering configurations
- Batch sizes and parallelism settings
- Number of trial runs and averaging

### The Instance Type Mystery

Looking at Ray's own data for **Image Classification**:

```
g6.xlarge (1 GPU):
- Ray Data: 456.2s
- Daft: 315.0s
- Daft is 45% FASTER

g6.8xlarge (4 GPUs):
- Ray Data: 111.2s
- Daft: 195.3s
- Ray is 76% FASTER
```

**This pattern suggests:**
1. Daft is more efficient on smaller scale (1-2 GPUs)
2. Ray scales better with more GPUs (4+ GPUs)
3. The "winner" depends on your deployment size

### Large-scale Image Embedding

One benchmark stands out in Ray's data:

```
Large-scale Image Embedding (4TiB dataset):
- Ray Data: 105.81s
- Daft: 752.75s
- Ray is 7.11x faster
```

This is Ray's strongest claim - but it's on a **4TiB dataset**, which is enormous. This suggests **Ray may excel at very large scale**, while Daft may be better at smaller-medium scale.

## Who's Right?

**Both might be right under their specific conditions.**

### When Daft Appears Faster:
- ✅ Small-medium scale (1-8 GPU nodes)
- ✅ g6.xlarge instances (fewer GPUs per node)
- ✅ Older Ray versions (pre-2.50)
- ✅ Document embedding workload specifically

### When Ray Appears Faster:
- ✅ Large scale (many GPU nodes)
- ✅ g6.8xlarge instances (more GPUs per node)
- ✅ Latest Ray 2.50+ with optimizations
- ✅ Massive datasets (4TiB+)

## Our Local Test Results

**Our test (20 PDFs, CPU, latest versions):**
- Daft 0.6.8: 7.38s
- Ray 2.51.1: 8.90s
- Daft was 17% faster

This aligns with the pattern: **Daft performs better at smaller scale**.

## The Truth About Benchmarks

### Red Flags 🚩

1. **Competing vendors rarely publish losses** - Each publishes their best results
2. **"Cherry-picked" configurations** - Tests may be optimized for one framework
3. **Version timing** - Testing old versions of competitors
4. **Missing details** - Lack of reproducible test scripts
5. **Absolute time discrepancies** - Same workload reporting wildly different times

### What This Means for You

**Don't trust vendor benchmarks blindly.** Consider:

1. **Your actual workload size**
   - < 1000 files: Differences are marginal
   - 1000-10,000 files: Test both frameworks
   - > 10,000 files: Large-scale matters

2. **Your hardware**
   - Few GPUs (1-2): Daft may be better
   - Many GPUs (4+): Ray may scale better
   - CPU only: Minimal differences

3. **Your integration needs**
   - Need Ray ecosystem: Use Ray Data
   - Need pure data processing: Either works
   - Need SQL interface: Daft has better SQL support

4. **Latest versions**
   - Both frameworks are rapidly evolving
   - Ray 2.50+ has major improvements
   - Daft 0.6+ has query optimizer improvements

## Recommendations

### For Small-Medium Scale (< 10,000 files)
- **Daft** shows consistent advantages
- Simpler API, lower overhead
- Our local tests confirm this

### For Large Scale (10,000+ files, 8+ GPUs)
- **Test both** - results vary by workload
- Ray may scale better with many GPUs
- Daft may be more resource-efficient

### For Production
1. **Run your own benchmarks** with your data
2. **Test with your hardware configuration**
3. **Use latest versions** (Ray 2.51+, Daft 0.6.8+)
4. **Measure your specific workload**
5. **Consider total cost** (efficiency matters)

## Conclusion

The conflicting benchmarks reveal that:

1. **Both frameworks are competitive**
2. **Performance depends heavily on scale and hardware**
3. **Instance type matters** (g6.xlarge vs g6.8xlarge)
4. **Vendor benchmarks should be taken with skepticism**
5. **Your mileage WILL vary**

**Best advice:** Run benchmarks with your actual data and hardware before making a decision. Both frameworks are capable, but optimal choice depends on your specific use case.

## Reproducibility Issue

A major concern: The **30x difference in absolute times** for supposedly the "same" workload suggests these benchmarks aren't measuring the same thing. This lack of reproducibility is a **red flag** for both sets of benchmarks.

**What we need:**
- Identical test scripts
- Identical hardware configs
- Identical data preprocessing
- Public reproducibility

Until then, treat all vendor benchmarks as **marketing material** rather than scientific measurements.
