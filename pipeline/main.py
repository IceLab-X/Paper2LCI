"""
Paper2LCI: LCA Table Extraction Pipeline

Extracts hierarchical Life Cycle Inventory (LCI) tables from scientific papers.

Pipeline stages (run automatically):
  0. PDF → Markdown        (MinerU)
  1. Source Tables         — raw tables transcribed from the paper
  2. Primary Tables        — first-pass LCI extraction
  3. Preliminary Tables    — augmented extraction using full-text + figures
  4. Refined Tables        — multi-agent iterative refinement (3 iterations)
  4.5. Organized Tables    — flow name hierarchy reorganization
  5. Evaluation            — automated quality scoring (5 dimensions)
"""

import sys
import argparse
import logging
from pathlib import Path
import asyncio

PROJECT_ROOT = Path(__file__).parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT / "codes"))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

import codes.pipeline as pipeline


def _resolve_path(path_str: str, base: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else base / p


def main():
    parser = argparse.ArgumentParser(
        description='Paper2LCI — Extract hierarchical LCI tables from scientific papers',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:

  # Process a single PDF (full pipeline):
  python main.py --pdf examples/paper.pdf

  # Process all PDFs in examples/ directory:
  python main.py --batch

  # Specify a custom output folder name:
  python main.py --pdf examples/paper.pdf --name my_paper

Output structure:
  outputs/
  └── <paper_name>/
      ├── paper.md                     ← Stage 0:   PDF → Markdown
      ├── source_tables.md             ← Stage 1:   Source Tables
      ├── primary_tables.md            ← Stage 2:   Primary Tables
      ├── preliminary_tables.md        ← Stage 3:   Preliminary Tables
      ├── refined_tables.md            ← Stage 4:   Refined Tables
      ├── refined_tables_organized.md  ← Stage 4.5: Hierarchical Tables
      └── evaluation_refined_*.json    ← Stage 5:   Quality Evaluation
        """
    )

    parser.add_argument('--pdf', type=str, default=None,
                        help='Path to a single PDF file to process')
    parser.add_argument('--batch', action='store_true',
                        help='Process all PDF files in the examples directory')
    parser.add_argument('--output', type=str, default='outputs',
                        help='Output directory (default: outputs)')
    parser.add_argument('--examples', type=str, default='examples',
                        help='PDF input directory for --batch (default: examples)')
    parser.add_argument('--name', type=str, default=None,
                        help='Paper name / output folder name (default: PDF filename stem)')
    parser.add_argument('--config', type=str, default=None,
                        help='Path to config.yaml (default: PROJECT_ROOT/config.yaml)')

    args = parser.parse_args()

    from codes.utils import load_config
    config = load_config(args.config)

    output_dir = _resolve_path(args.output, PROJECT_ROOT)
    examples_dir = _resolve_path(args.examples, PROJECT_ROOT)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"{'='*70}")
    logger.info(f"Project root:     {PROJECT_ROOT}")
    logger.info(f"Output directory: {output_dir}")
    logger.info(f"Config:           {Path(args.config) if args.config else PROJECT_ROOT / 'config.yaml'}")
    logger.info(f"{'='*70}\n")

    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    try:
        if args.batch:
            asyncio.run(pipeline.process_batch_pdfs(examples_dir, output_dir, config))
        elif args.pdf:
            pdf_path = Path(args.pdf)
            if not pdf_path.is_absolute():
                pdf_path = PROJECT_ROOT / pdf_path
            paper_name = args.name or pdf_path.stem
            asyncio.run(pipeline.run_full_pipeline(pdf_path, output_dir, paper_name, config))
        else:
            logger.info("No input specified. Use --pdf or --batch.\n")
            parser.print_help()
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"\nError: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
