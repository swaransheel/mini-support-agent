"""
build_index.py – Loads markdown policy files, chunks them with
MarkdownHeaderTextSplitter, embeds them with GoogleGenerativeAIEmbeddings,
and persists a FAISS vector store to disk.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
# Resolve paths relative to the project root (one level above src/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DOCS_DIR = PROJECT_ROOT / "sample_data" / "docs"
FAISS_INDEX_DIR = PROJECT_ROOT / "faiss_index"

# Load environment variables from .env at project root
load_dotenv(PROJECT_ROOT / ".env")


def build_index() -> None:
    """Read markdown files, split, embed, and save FAISS index."""

    if not os.getenv("GEMINI_API_KEY"):
        print("ERROR: GEMINI_API_KEY is not set.  Copy .env.example → .env and add your key.")
        sys.exit(1)

    # 1. Define headers to split on
    headers_to_split_on = [
        ("#", "Header1"),
        ("##", "Header2"),
    ]
    splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)

    # 2. Load & split every markdown file
    all_documents: list[Document] = []
    md_files = sorted(SAMPLE_DOCS_DIR.glob("*.md"))
    if not md_files:
        print(f"ERROR: No .md files found in {SAMPLE_DOCS_DIR}")
        sys.exit(1)

    for md_path in md_files:
        print(f"  [*] Processing {md_path.name} ...")
        raw_text = md_path.read_text(encoding="utf-8")
        chunks = splitter.split_text(raw_text)

        for chunk in chunks:
            # Build rich metadata
            section = chunk.metadata.get("Header2", chunk.metadata.get("Header1", "General"))
            chunk.metadata["source"] = md_path.name
            chunk.metadata["section"] = section
            all_documents.append(chunk)

    print(f"\n  [OK] Total chunks: {len(all_documents)}")

    # 3. Embed & build FAISS index
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )

    print("  [..] Building FAISS index ...")
    vector_store = FAISS.from_documents(all_documents, embeddings)

    # 4. Save locally
    FAISS_INDEX_DIR.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(FAISS_INDEX_DIR))
    print(f"  [OK] Index saved to {FAISS_INDEX_DIR}\n")


if __name__ == "__main__":
    build_index()
