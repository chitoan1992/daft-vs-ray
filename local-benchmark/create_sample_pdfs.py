"""Generate sample PDF files for local benchmarking using PyMuPDF."""
import pymupdf
from pathlib import Path
import random

def create_sample_pdf(filename: str, num_pages: int = 5):
    """Create a PDF with multiple pages of sample text."""
    doc = pymupdf.Document()

    for page_num in range(num_pages):
        page = doc.new_page()

        # Add title
        text = f"Sample Document - Page {page_num + 1}\n\n"

        # Add multiple paragraphs of text
        for para in range(10):
            text += f"Paragraph {para + 1}: " + (
                "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
                "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
                "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris. "
                "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum. "
            ) * 3 + "\n\n"

        # Insert text into page
        rect = page.rect
        page.insert_textbox(
            pymupdf.Rect(50, 50, rect.width - 50, rect.height - 50),
            text,
            fontsize=11,
            align=pymupdf.TEXT_ALIGN_LEFT
        )

    doc.save(filename)
    doc.close()

# Create test PDFs directory
output_dir = Path("test_pdfs")
output_dir.mkdir(exist_ok=True)

# Generate 20 sample PDFs with varying page counts
print("Generating sample PDFs...")
for i in range(20):
    num_pages = random.randint(3, 10)
    filename = output_dir / f"sample_document_{i+1:03d}.pdf"
    create_sample_pdf(str(filename), num_pages)
    print(f"Created {filename} with {num_pages} pages")

print(f"\nGenerated {len(list(output_dir.glob('*.pdf')))} PDF files")
