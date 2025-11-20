"""Ray Data benchmark with GPU acceleration (MPS) and configurable concurrency."""
from __future__ import annotations

import time
import sys
from pathlib import Path
import pymupdf
import torch
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import ray
import ray.data

# Configuration
EMBED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384
INPUT_DIR = "test_pdfs"
MAX_PDF_PAGES = 100
CHUNK_SIZE = 2048
CHUNK_OVERLAP = 200
EMBEDDING_BATCH_SIZE = 10

# Get concurrency from command line (default: 1)
CONCURRENCY = int(sys.argv[1]) if len(sys.argv) > 1 else 1
OUTPUT_PATH = f"output/ray_gpu_results_conc{CONCURRENCY}"

# Initialize Ray
ray.init(ignore_reinit_error=True)


def extract_text_from_pdf(row):
    """Extract text from PDF file."""
    try:
        pdf_path = row["path"]
        doc = pymupdf.Document(pdf_path)
        if len(doc) > MAX_PDF_PAGES:
            print(f"Skipping PDF {pdf_path} because it has {len(doc)} pages")
            return
        for page in doc:
            row["page_text"] = page.get_text()
            row["page_number"] = page.number
            yield row
    except Exception as e:
        print(f"Error extracting text from PDF {row['path']}: {e}")
        return


def chunker(row):
    """Chunk text into smaller pieces."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    page_text = row.pop("page_text")
    chunk_iter = splitter.split_text(page_text)
    for chunk_index, text in enumerate(chunk_iter):
        row["chunk"] = text
        row["chunk_id"] = chunk_index
        yield row


class Embedder:
    """Embedding class using sentence transformers with MPS GPU."""

    def __init__(self):
        # Use MPS (Apple Metal) if available, otherwise CPU
        if torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"

        print(f"Embedder initialized on device: {device}")
        self.model = SentenceTransformer(EMBED_MODEL_ID, device=device)

    def __call__(self, batch):
        embedding = self.model.encode(
            batch["chunk"],
        )
        batch["embedding"] = embedding
        return batch


def main():
    """Run the Ray Data GPU benchmark."""
    device_name = "GPU (MPS)" if torch.backends.mps.is_available() else "CPU"

    print("=" * 60)
    print(f"RAY DATA BENCHMARK - Document Embedding")
    print(f"Device: {device_name}")
    print(f"Concurrency: {CONCURRENCY}")
    print("=" * 60)

    # Get list of PDF files
    pdf_files = list(Path(INPUT_DIR).glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files")

    if not pdf_files:
        print("No PDF files found! Please generate sample PDFs first.")
        return

    start_time = time.time()

    # Create dataset from PDF paths
    data = [{"path": str(p)} for p in pdf_files]
    ds = ray.data.from_items(data)

    # Process pipeline
    ds = ds.flat_map(extract_text_from_pdf)
    ds = ds.flat_map(chunker)
    ds = ds.map_batches(
        Embedder,
        concurrency=CONCURRENCY,
        num_gpus=0.0,  # MPS doesn't use GPU reservation
        batch_size=EMBEDDING_BATCH_SIZE,
    )
    ds = ds.select_columns(["path", "page_number", "chunk_id", "chunk", "embedding"])

    # Write results
    ds.write_parquet(OUTPUT_PATH)

    end_time = time.time()
    runtime = end_time - start_time

    print(f"\n{'=' * 60}")
    print(f"RAY DATA Runtime: {runtime:.2f} seconds ({runtime/60:.2f} minutes)")
    print(f"Device: {device_name}")
    print(f"Concurrency: {CONCURRENCY}")
    print(f"{'=' * 60}\n")

    # Shutdown Ray
    ray.shutdown()

    return runtime


if __name__ == "__main__":
    main()
