"""Daft benchmark with GPU acceleration (MPS) and configurable concurrency."""
from __future__ import annotations

import time
import sys
from pathlib import Path
import pymupdf
import torch
from langchain.text_splitter import RecursiveCharacterTextSplitter
import daft
from daft import col

# Configuration
EMBED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384
INPUT_DIR = "test_pdfs"
MAX_PDF_PAGES = 100
CHUNK_SIZE = 2048
CHUNK_OVERLAP = 200
EMBEDDING_BATCH_SIZE = 10

# Get concurrency from command line (default: 1)
MAX_CONCURRENCY = int(sys.argv[1]) if len(sys.argv) > 1 else 1
OUTPUT_PATH = f"output/daft_gpu_results_conc{MAX_CONCURRENCY}"

# Use Ray runner for distributed processing
daft.set_runner_ray()


def extract_text_from_parsed_pdf(pdf_path):
    """Extract text from PDF file."""
    try:
        doc = pymupdf.Document(pdf_path)
        if len(doc) > MAX_PDF_PAGES:
            print(f"Skipping PDF because it has {len(doc)} pages")
            return None
        page_texts = [
            {"text": page.get_text(), "page_number": page.number} for page in doc
        ]
        return page_texts
    except Exception as e:
        print(f"Error extracting text from PDF {e}")
        return None


def chunk(text):
    """Chunk text into smaller pieces."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunk_iter = splitter.split_text(text)
    chunks = []
    for chunk_index, text in enumerate(chunk_iter):
        chunks.append(
            {
                "text": text,
                "chunk_id": chunk_index,
            }
        )
    return chunks


@daft.cls(max_concurrency=MAX_CONCURRENCY, gpus=0)  # MPS doesn't need GPU reservation
class Embedder:
    """Embedding class using sentence transformers with MPS GPU."""

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        # Use MPS (Apple Metal) if available, otherwise CPU
        if torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"

        print(f"Embedder initialized on device: {device}")
        self.model = SentenceTransformer(EMBED_MODEL_ID, device=device)

    @daft.method.batch(
        return_dtype=daft.DataType.fixed_size_list(daft.DataType.float32(), EMBEDDING_DIM),
        batch_size=EMBEDDING_BATCH_SIZE,
    )
    def __call__(self, text_col):
        if len(text_col) == 0:
            return []
        embeddings = self.model.encode(
            text_col.to_pylist(),
        )
        return embeddings


def main():
    """Run the Daft GPU benchmark."""
    device_name = "GPU (MPS)" if torch.backends.mps.is_available() else "CPU"

    print("=" * 60)
    print(f"DAFT BENCHMARK - Document Embedding")
    print(f"Device: {device_name}")
    print(f"Concurrency: {MAX_CONCURRENCY}")
    print("=" * 60)

    # Get list of PDF files
    pdf_files = list(Path(INPUT_DIR).glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files")

    if not pdf_files:
        print("No PDF files found! Please generate sample PDFs first.")
        return

    start_time = time.time()

    # Create dataframe with PDF paths
    df = daft.from_pydict({"pdf_path": [str(p) for p in pdf_files]})

    # Extract text from PDFs
    pages_struct_type = daft.DataType.struct(
        fields={"text": daft.DataType.string(), "page_number": daft.DataType.int64()}
    )
    df = df.with_column(
        "pages",
        df["pdf_path"].apply(
            extract_text_from_parsed_pdf,
            return_dtype=daft.DataType.list(pages_struct_type),
        ),
    )

    # Explode pages
    df = df.explode("pages")
    df = df.with_columns(
        {"page_text": col("pages")["text"], "page_number": col("pages")["page_number"]}
    )
    df = df.where(daft.col("page_text").not_null())

    # Chunk text
    chunks_struct_type = daft.DataType.struct(
        fields={"text": daft.DataType.string(), "chunk_id": daft.DataType.int64()}
    )
    df = df.with_column(
        "chunks",
        df["page_text"].apply(
            chunk, return_dtype=daft.DataType.list(chunks_struct_type)
        ),
    )

    # Explode chunks
    df = df.explode("chunks")
    df = df.with_columns(
        {"chunk": col("chunks")["text"], "chunk_id": col("chunks")["chunk_id"]}
    )
    df = df.where(daft.col("chunk").not_null())

    # Generate embeddings
    df = df.with_column("embedding", Embedder()(df["chunk"]))

    # Select final columns
    df = df.select("pdf_path", "page_number", "chunk_id", "chunk", "embedding")

    # Write results
    df.write_parquet(OUTPUT_PATH)

    end_time = time.time()
    runtime = end_time - start_time

    print(f"\n{'=' * 60}")
    print(f"DAFT Runtime: {runtime:.2f} seconds ({runtime/60:.2f} minutes)")
    print(f"Device: {device_name}")
    print(f"Concurrency: {MAX_CONCURRENCY}")
    print(f"{'=' * 60}\n")

    return runtime


if __name__ == "__main__":
    main()
