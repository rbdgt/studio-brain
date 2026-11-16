import sys
from pathlib import Path
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import ThreadedPdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

def convert_pdfs(pdf_paths: list[str], enable_ocr: bool = False):
    out_dir = Path(__file__).parent / "manuals" / "raw"
    out_dir.mkdir(parents=True, exist_ok=True)

    pipeline_options = ThreadedPdfPipelineOptions(
        do_ocr=enable_ocr,
        do_table_structure=True,
        accelerator_options=AcceleratorOptions(device=AcceleratorDevice.CUDA),
        layout_batch_size=32,   # Lower to 16 if you have <= 8GB VRAM
        table_batch_size=4,     # Keep at 4; table recognition uses more VRAM
        ocr_batch_size=16,
    )

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    for pdf_path in pdf_paths:
        source = Path(pdf_path)
        print(f"Processing {source.name} on GPU...")
        result = converter.convert(source)
        out_file = out_dir / f"{source.stem}.md"
        out_file.write_text(result.document.export_to_markdown(), encoding="utf-8")
        print(f"Saved -> {out_file}")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--ocr"]
    use_ocr = "--ocr" in sys.argv[1:]
    convert_pdfs(args, enable_ocr=use_ocr)