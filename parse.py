#!/usr/bin/env python3
"""
OpenDataLoader PDF - Financial Document Parser Example

This script demonstrates how to parse a financial document (like an income statement),
redact sensitive customer details (PII) using the safety filter, and extract clean
Markdown and JSON data for downstream RAG or LLM pipelines.

Prerequisites:
    1. Java JDK 11+ must be installed on your system.
    2. Python libraries: pip install opendataloader-pdf

Optional (for Hybrid AI mode with high table accuracy):
    pip install "opendataloader-pdf[hybrid]"
    (Must start the server in terminal: opendataloader-pdf-hybrid --port 5002)
"""

import os
import sys
import json
import argparse
from pathlib import Path
import opendataloader_pdf


def run_parsing(
    pdf_path: str,
    output_dir: str = "output",
    use_hybrid: bool = False,
    hybrid_mode: str = "full",
    enable_sanitization: bool = True,
    image_output: str = "off"
):
    print("=" * 60)
    print(f"Parsing File:                   {pdf_path}")
    print(f"Sanitization (Redact PII):      {'ENABLED' if enable_sanitization else 'DISABLED'}")
    print(f"Hybrid AI Mode (High-Accuracy): {'ENABLED' if use_hybrid else 'DISABLED'}")
    print(f"Hybrid Triage Mode:             {hybrid_mode.upper()}")
    print(f"Image Output Mode:              {image_output.upper()}")
    print("=" * 60)

    # 1. Choose output formats
    # json: provides exact coordinates (bounding boxes) for auditing/citing numbers.
    # markdown: clean structured layout suitable for LLM context / chunking.
    formats = ["json", "markdown"]

    # 2. Configure hybrid mode option
    hybrid_option = "docling-fast" if use_hybrid else "off"

    try:
        # Run conversion
        opendataloader_pdf.convert(
            input_path=pdf_path,
            output_dir=output_dir,
            format=formats,
            sanitize=enable_sanitization,
            hybrid=hybrid_option,
            hybrid_mode=hybrid_mode,
            image_output=image_output,
            quiet=False
        )

        print("\n[Success] Extraction completed successfully!")

        # 3. Locating output files
        pdf_name = Path(pdf_path).stem
        json_output = Path(output_dir) / f"{pdf_name}.json"
        md_output = Path(output_dir) / f"{pdf_name}.md"

        print(f"-> Markdown file generated at: {md_output.resolve()}")
        print(f"-> JSON file generated at:     {json_output.resolve()}")

        # 4. Preview the extracted JSON structure
        if json_output.exists():
            with open(json_output, encoding="utf-8") as f:
                data = json.load(f)

            pages = data.get("number of pages", 0)
            print(f"\nDocument Summary:")
            print(f"  - Total Pages: {pages}")

            # Look at extracted children/elements
            kids = data.get("kids", [])
            print(f"  - Extracted {len(kids)} layout elements.")

            # If it's still just 1 image element and hybrid mode was off, warn the user
            if not use_hybrid and len(kids) == 1 and kids[0].get("type") == "image":
                print("\n[Warning] The output contains only a single raw image block.")
                print("This PDF is scanned or image-based. You MUST run with --hybrid to extract text.")

            print("\nPreview of top 5 extracted structural elements:")
            for i, kid in enumerate(kids[:5]):
                el_type = kid.get("type", "unknown")
                content = kid.get("content", "").replace("\n", " ").strip()
                # Truncate content for nice print preview
                if len(content) > 80:
                    content = content[:77] + "..."
                print(f"    [{i+1}] Type: {el_type:<10} | Content: {content}")

    except FileNotFoundError as e:
        print(f"\n[Error] Java is not installed or not in your system PATH.", file=sys.stderr)
        print("Please install Java JDK 11+ to run the local parser.", file=sys.stderr)
    except Exception as e:
        print(f"\n[Error] An error occurred during conversion: {e}", file=sys.stderr)


def main():
    script_dir = Path(__file__).resolve().parent
    default_sample = script_dir / "samples" / "pdf" / "issue-336-conto-economico-bialetti.pdf"

    parser = argparse.ArgumentParser(description="Parse financial PDF documents.")
    parser.add_argument(
        "pdf_path",
        nargs="?",
        default=str(default_sample),
        help="Path to the PDF file to convert"
    )
    parser.add_argument(
        "--hybrid",
        action="store_true",
        help="Enable local Hybrid AI models to extract text from images and scans"
    )
    parser.add_argument(
        "--hybrid-mode",
        choices=["auto", "full"],
        default="full",
        help="Hybrid triage mode: auto (dynamic triage) or full (skip triage, force all pages to backend)"
    )
    parser.add_argument(
        "--no-sanitize",
        action="store_true",
        help="Disable automatic PII sanitization (redaction)"
    )
    parser.add_argument(
        "--image-output",
        choices=["off", "embedded", "external"],
        default="off",
        help="How to output extracted images: off (default), embedded, or external"
    )

    args = parser.parse_args()

    if not os.path.exists(args.pdf_path):
        print(f"Error: Input file '{args.pdf_path}' not found.")
        print("Please place a PDF in that path or pass a custom PDF file path.")
        sys.exit(1)

    run_parsing(
        pdf_path=args.pdf_path,
        output_dir="output",
        use_hybrid=args.hybrid,
        hybrid_mode=args.hybrid_mode,
        enable_sanitization=not args.no_sanitize,
        image_output=args.image_output
    )


if __name__ == "__main__":
    main()
