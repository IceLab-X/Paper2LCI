import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def get_example_pdfs(examples_dir: Path):
    """Get all PDF files from the examples directory"""
    if not examples_dir.exists():
        logger.warning(f"Examples directory not found: {examples_dir}")
        return []
    
    pdf_files = list(examples_dir.glob("*.pdf"))
    logger.info(f"Found {len(pdf_files)} PDF files in: {examples_dir}")
    
    return sorted(pdf_files)


async def process_single_pdf(pdf_path: Path, output_dir: Path, paper_name: str = None):
    """Process single PDF file (Stage 0)"""
    from codes.stage0_pdf_process import parsing_service
    
    if not pdf_path.exists():
        logger.error(f"PDF file not found: {pdf_path}")
        return False
    
    # Extract paper_name from filename if not specified
    if paper_name is None:
        paper_name = pdf_path.stem
    
    # Check if already processed
    paper_md_path = output_dir / paper_name / "paper.md"
    if paper_md_path.exists():
        logger.info(f"[INFO] Skip processed PDF: {pdf_path.name} (paper.md exists)")
        return True
    
    logger.info(f"\n{'='*70}")
    logger.info(f"Start processing: {pdf_path.name}")
    logger.info(f"   Output directory: {output_dir}/{paper_name}/")
    logger.info(f"{'='*70}")
    
    try:
        md_path, quality = await parsing_service.parse_pdf(
            pdf_path=str(pdf_path),
            output_dir=str(output_dir),
            paper_name=paper_name
        )
        
        if quality == "FAILED":
            logger.error(f"PDF conversion failed: {pdf_path.name}")
            return False
        
        logger.info(f"\nProcessing completed!")
        logger.info(f"   Markdown file: {md_path}")
        logger.info(f"   Parse quality: {quality}")
        
        return True
        
    except Exception as e:
        logger.error(f"Processing failed: {e}", exc_info=True)
        return False


async def process_batch_pdfs(examples_dir: Path, output_dir: Path):
    """Process PDF files in batch (Stage 0 Batch)"""
    
    pdf_files = get_example_pdfs(examples_dir)
    
    if not pdf_files:
        logger.warning("No PDF files found to process")
        return
    
    logger.info(f"\n{'='*70}")
    logger.info(f"Batch processing started: {len(pdf_files)} PDF files total")
    logger.info(f"{'='*70}\n")
    
    successful = 0
    failed = 0
    
    for idx, pdf_path in enumerate(pdf_files, 1):
        logger.info(f"\n[{idx}/{len(pdf_files)}] Processing file: {pdf_path.name}")
        
        success = await process_single_pdf(pdf_path, output_dir)
        if success:
            successful += 1
        else:
            failed += 1
    
    # Output summary
    logger.info(f"\n{'='*70}")
    logger.info(f"Processing summary:")
    logger.info(f"   Success: {successful}")
    logger.info(f"   Failed: {failed}")
    logger.info(f"   Output directory: {output_dir}")
    logger.info(f"{'='*70}\n")


def extract_source_tables_for_paper(paper_name: str, output_dir: Path, config: dict) -> bool:
    """Stage 1: Source Tables Extraction"""
    from codes.stage1_source_tables import extract_source_tables
    
    paper_md_path = output_dir / paper_name / "paper.md"
    
    if not paper_md_path.exists():
        logger.error(f"File not found: {paper_md_path}")
        return False
    
    # Check if already extracted
    tables_path = output_dir / paper_name / "source_tables.md"
    if tables_path.exists():
        logger.info(f"[INFO] Skip extracted paper: {paper_name} (source_tables.md exists)")
        return True
    
    try:
        lca_output_dir = output_dir / paper_name
        result = extract_source_tables(str(paper_md_path), config, str(lca_output_dir))
        return True
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        return False


def extract_primary_tables_for_paper(paper_name: str, output_dir: Path, config: dict) -> bool:
    """Stage 2: Primary Tables Extraction"""
    from codes.stage2_primary_tables import extract_primary_tables

    source_tables_md_path = output_dir / paper_name / "source_tables.md"

    if not source_tables_md_path.exists():
        logger.error(f"File not found: {source_tables_md_path}")
        logger.error("Please run Stage 1 to generate source_tables.md first")
        return False

    # Check if already generated
    primary_tables_path = output_dir / paper_name / "primary_tables.md"
    if primary_tables_path.exists():
        logger.info(f"[INFO] Skip generated paper: {paper_name} (primary_tables.md exists)")
        return True

    try:
        lca_output_dir = output_dir / paper_name
        extract_primary_tables(str(source_tables_md_path), config, str(lca_output_dir))
        return True
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        return False


def extract_preliminary_tables_for_paper(paper_name: str, output_dir: Path, config: dict) -> bool:
    """Stage 3: Preliminary Tables Extraction"""
    from codes.stage3_preliminary_tables import extract_preliminary_tables
    
    primary_tables_md_path = output_dir / paper_name / "primary_tables.md"
    paper_md_path = output_dir / paper_name / "paper.md"
    
    if not primary_tables_md_path.exists():
        logger.error(f"File not found: {primary_tables_md_path}")
        logger.error("Please run Stage 2 to generate primary_tables.md first")
        return False
    
    if not paper_md_path.exists():
        logger.error(f"File not found: {paper_md_path}")
        logger.error("Please run Stage 0 to generate paper.md first")
        return False
    
    # Check if already generated
    preliminary_tables_path = output_dir / paper_name / "preliminary_tables.md"
    if preliminary_tables_path.exists():
        logger.info(f"[INFO] Skip generated paper: {paper_name} (preliminary_tables.md exists)")
        return True
    
    try:
        lca_output_dir = output_dir / paper_name
        extract_preliminary_tables(str(primary_tables_md_path), str(paper_md_path), config, str(lca_output_dir))
        return True
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        return False


def refine_tables_for_paper(paper_name: str, output_dir: Path, config: dict) -> bool:
    """
    Stage 4: Refined Tables Extraction (Multi-agent Refinement)
    Refine and correct Preliminary Tables by invoking three Agents sequentially
    """
    from codes.stage4_refine_tables import extract_refined_tables
    
    primary_tables_md_path = output_dir / paper_name / "primary_tables.md"
    preliminary_tables_md_path = output_dir / paper_name / "preliminary_tables.md"
    paper_md_path = output_dir / paper_name / "paper.md"
    
    if not primary_tables_md_path.exists():
        logger.error(f"File not found: {primary_tables_md_path}")
        logger.error("Please run Stage 2 to generate primary_tables.md first")
        return False
    
    if not preliminary_tables_md_path.exists():
        logger.error(f"File not found: {preliminary_tables_md_path}")
        logger.error("Please run Stage 3 to generate preliminary_tables.md first")
        return False
    
    if not paper_md_path.exists():
        logger.error(f"File not found: {paper_md_path}")
        logger.error("Please run Stage 0 to generate paper.md first")
        return False
    
    # Check if already generated
    refined_tables_path = output_dir / paper_name / "refined_tables.md"
    if refined_tables_path.exists():
        logger.info(f"[INFO] Skip generated paper: {paper_name} (refined_tables.md exists)")
        return True
    
    try:
        lca_output_dir = output_dir / paper_name
        # 0/None means rely on Stage 4's own FIXED_ITERATIONS constant
        max_iterations = config.get("refinement", {}).get("max_iterations", 0)
        extract_refined_tables(
            str(primary_tables_md_path),
            str(preliminary_tables_md_path),
            str(paper_md_path),
            config,
            str(lca_output_dir),
            max_iterations=max_iterations
        )
        return True
    except Exception as e:
        logger.error(f"Refinement failed: {e}")
        return False


def evaluate_lca_tables_for_paper(paper_name: str, output_dir: Path, config: dict) -> bool:
    """Stage 5: Evaluate the final refined (organized) LCI tables."""
    from codes.stage5_evaluation import evaluate_lca_tables

    refined_tables_path = output_dir / paper_name / "refined_tables.md"
    paper_md_path = output_dir / paper_name / "paper.md"

    if not paper_md_path.exists():
        logger.error(f"File not found: {paper_md_path}")
        return False

    if not refined_tables_path.exists():
        logger.error(f"File not found: {refined_tables_path}")
        logger.error("Please run Stage 4 to generate refined_tables.md first")
        return False

    try:
        result = evaluate_lca_tables(
            str(refined_tables_path),
            str(paper_md_path),
            config,
            str(output_dir / paper_name),
            tables_type="refined"
        )
        return result is not None
    except Exception as e:
        logger.error(f"Evaluation failed: {e}")
        return False


def run_full_pipeline_for_paper(paper_name: str, output_dir: Path, config: dict) -> bool:
    """Run stages 1–5 (source → evaluate) for a paper already converted to Markdown."""
    steps = [
        ("Stage 1: Source Tables",      lambda: extract_source_tables_for_paper(paper_name, output_dir, config)),
        ("Stage 2: Primary Tables",     lambda: extract_primary_tables_for_paper(paper_name, output_dir, config)),
        ("Stage 3: Preliminary Tables", lambda: extract_preliminary_tables_for_paper(paper_name, output_dir, config)),
        ("Stage 4: Refined Tables",     lambda: refine_tables_for_paper(paper_name, output_dir, config)),
        ("Stage 5: Evaluation",         lambda: evaluate_lca_tables_for_paper(paper_name, output_dir, config)),
    ]
    for name, step in steps:
        logger.info(f"\n{'='*70}")
        logger.info(name)
        logger.info(f"{'='*70}")
        if not step():
            logger.error(f"{name} failed, stopping pipeline")
            return False
    return True


async def run_full_pipeline(pdf_path: Path, output_dir: Path, paper_name: str, config: dict) -> bool:
    """Run the complete pipeline: PDF → hierarchical LCI tables + evaluation."""
    logger.info(f"\n{'='*70}")
    logger.info(f"Paper2LCI: {paper_name}")
    logger.info(f"{'='*70}\n")

    success = await process_single_pdf(pdf_path, output_dir, paper_name)
    if not success:
        logger.error("Stage 0 (PDF → Markdown) failed, stopping pipeline")
        return False

    return run_full_pipeline_for_paper(paper_name, output_dir, config)


async def process_batch_pdfs(examples_dir: Path, output_dir: Path, config: dict):
    """Run the full pipeline for every PDF in examples_dir."""
    pdf_files = get_example_pdfs(examples_dir)
    if not pdf_files:
        logger.warning("No PDF files found to process")
        return

    logger.info(f"\n{'='*70}")
    logger.info(f"Batch processing: {len(pdf_files)} PDF files")
    logger.info(f"{'='*70}\n")

    for idx, pdf_path in enumerate(pdf_files, 1):
        paper_name = pdf_path.stem
        logger.info(f"\n[{idx}/{len(pdf_files)}] {pdf_path.name}")
        await run_full_pipeline(pdf_path, output_dir, paper_name, config)

    logger.info(f"\n{'='*70}")
    logger.info("Batch processing completed")
    logger.info(f"{'='*70}\n")
