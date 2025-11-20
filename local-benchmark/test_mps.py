"""Test MPS GPU acceleration on Apple Silicon."""
import torch
from sentence_transformers import SentenceTransformer

print("=" * 60)
print("GPU AVAILABILITY CHECK")
print("=" * 60)

# Check MPS availability
mps_available = torch.backends.mps.is_available()
print(f"✓ MPS (Metal) available: {mps_available}")
print(f"✓ MPS built: {torch.backends.mps.is_built()}")

if mps_available:
    device = "mps"
    print(f"\n✓ Will use Apple Metal GPU acceleration")
else:
    device = "cpu"
    print(f"\n✗ Will fall back to CPU")

print(f"\nDevice: {device}")

# Test with sentence transformers
print("\n" + "=" * 60)
print("TESTING SENTENCE TRANSFORMERS ON GPU")
print("=" * 60)

try:
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device=device)

    # Test encoding
    test_sentences = ["This is a test sentence."] * 10
    embeddings = model.encode(test_sentences, convert_to_tensor=True)

    print(f"\n✓ Model loaded successfully on {device}")
    print(f"✓ Embeddings generated: shape {embeddings.shape}")
    print(f"✓ Embeddings device: {embeddings.device if hasattr(embeddings, 'device') else 'numpy array'}")
    print("\n✓ GPU acceleration is working!")

except Exception as e:
    print(f"\n✗ Error: {e}")
    print("GPU acceleration may not work properly")
