"""PDF -> `manuals/raw/<stem>.md` with Docling.

    python tools/ingest_manual.py "pdfs_to_process/Manual.pdf"
    python tools/ingest_manual.py "pdfs_to_process/Scanned.pdf" --ocr          # image-only
    python tools/ingest_manual.py "pdfs_to_process/Scanned.pdf" --ocr --pages 1-3 --out manuals/raw/_probe.md
    python tools/ingest_manual.py "pdfs_to_process/Big.pdf" --ocr --pages 1-40 --out manuals/raw/Big.md
    python tools/ingest_manual.py "pdfs_to_process/Big.pdf" --ocr --pages 41-80 --out manuals/raw/Big.md --append

OCR uses EasyOCR on the GPU by default; `--device cpu` is the fallback. The raw
folder is a source of truth: probes go to a `_` file, which git ignores.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Optional

from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import EasyOcrOptions, ThreadedPdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

RAW_DIR = Path(__file__).resolve().parent.parent / "manuals" / "raw"


def parse_pages(value: Optional[str]) -> Optional[tuple[int, int]]:
    if not value:
        return None
    match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", value.strip())
    if not match:
        raise SystemExit(f"--pages must look like 1-40, not {value!r}")
    first, last = int(match.group(1)), int(match.group(2))
    if first < 1 or last < first:
        raise SystemExit(f"--pages range is invalid: {value!r}")
    return (first, last)


def pick_device(choice: str) -> AcceleratorDevice:
    if choice == "cpu":
        return AcceleratorDevice.CPU
    try:
        import torch

        has_cuda = torch.cuda.is_available()
    except Exception:  # noqa: BLE001 - no torch means CPU
        has_cuda = False
    if choice == "cuda" and not has_cuda:
        raise SystemExit("--device cuda requested, but torch.cuda.is_available() is False")
    return AcceleratorDevice.CUDA if has_cuda else AcceleratorDevice.CPU


def convert_pdfs(
    pdf_paths: list[str],
    *,
    ocr: bool = False,
    pages: Optional[tuple[int, int]] = None,
    out: Optional[Path] = None,
    append: bool = False,
    device: str = "auto",
    layout_batch: int = 8,
    table_batch: int = 2,
    ocr_batch: int = 4,
    lang: str = "en",
    scale: float = 3.0,
) -> list[Path]:
    if out is not None and len(pdf_paths) > 1:
        raise SystemExit("--out takes one PDF; a batch run writes one file per PDF")
    accelerator = pick_device(device)
    pipeline_options = ThreadedPdfPipelineOptions(
        do_ocr=ocr,
        do_table_structure=True,
        accelerator_options=AcceleratorOptions(device=accelerator),
        layout_batch_size=layout_batch,
        table_batch_size=table_batch,
        ocr_batch_size=ocr_batch,
    )
    if ocr:
        pipeline_options.ocr_options = EasyOcrOptions(
            lang=[lang],
            scale=scale,
            download_enabled=True,
        )
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
    )

    written: list[Path] = []
    for pdf_path in pdf_paths:
        source = Path(pdf_path)
        print(f"Processing {source.name} ({accelerator.value}, ocr={ocr}, pages={pages or 'all'})...", flush=True)
        kwargs = {"page_range": pages} if pages else {}
        result = converter.convert(source, **kwargs)
        text = result.document.export_to_markdown()
        out_file = out or (RAW_DIR / f"{source.stem}.md")
        out_file.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append and out_file.exists() else "w"
        with out_file.open(mode, encoding="utf-8") as handle:
            if mode == "a":
                handle.write("\n\n")
            handle.write(text)
        print(f"Saved -> {out_file} ({mode})", flush=True)
        written.append(out_file)
    return written


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="PDF -> manuals/raw markdown via Docling.")
    parser.add_argument("pdfs", nargs="+")
    parser.add_argument("--ocr", action="store_true", help="run OCR (required for image-only PDFs)")
    parser.add_argument("--pages", default="", help="1-based inclusive range, e.g. 1-40")
    parser.add_argument("--out", default="", help="write this file instead of manuals/raw/<stem>.md")
    parser.add_argument("--append", action="store_true", help="append to --out (chunked OCR)")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--layout-batch", type=int, default=8)
    parser.add_argument("--table-batch", type=int, default=2)
    parser.add_argument("--ocr-batch", type=int, default=4)
    parser.add_argument("--lang", default="en")
    parser.add_argument("--scale", type=float, default=3.0, help="EasyOCR render scale (2.0 saves VRAM)")
    args = parser.parse_args(argv)
    convert_pdfs(
        args.pdfs,
        ocr=args.ocr,
        pages=parse_pages(args.pages),
        out=Path(args.out) if args.out else None,
        append=args.append,
        device=args.device,
        layout_batch=args.layout_batch,
        table_batch=args.table_batch,
        ocr_batch=args.ocr_batch,
        lang=args.lang,
        scale=args.scale,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
