#!/usr/bin/env python3
"""CLI script to bulk-embed existing files into the memory database."""
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
from rich.table import Table

from config import settings
from database import get_collection
from embeddings.pipeline import process_file
from utils.hashing import file_content_hash

console = Console()

# Rough cost estimates per Gemini API call (USD)
COST_PER_TEXT_EMBED = 0.00001      # text-embedding-004: ~$0.00001/call
COST_PER_VISION_CALL = 0.000075    # gemini-1.5-flash vision: ~$0.000075/call
COST_PER_AUDIO_CALL = 0.0001       # gemini-1.5-flash audio: ~$0.0001/call

VISION_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".mov"}
AUDIO_EXTS = {".m4a", ".mp3", ".wav"}


def collect_files(dirs: tuple[str, ...]) -> list[Path]:
    supported = set(settings.supported_extensions)
    files = []
    for d in dirs:
        expanded = Path(d).expanduser()
        if not expanded.exists():
            console.print(f"[yellow]Directory does not exist, skipping: {expanded}[/yellow]")
            continue
        for f in expanded.rglob("*"):
            if f.is_file() and f.suffix.lower() in supported:
                files.append(f)
    return files


def is_already_embedded(file_path: str) -> bool:
    try:
        collection = get_collection()
        current_hash = file_content_hash(file_path)
        existing = collection.get(
            where={"file_path": {"$eq": str(Path(file_path).resolve())}},
            include=["metadatas"],
        )
        if existing["ids"]:
            return existing["metadatas"][0].get("original_hash", "") == current_hash
    except Exception:
        pass
    return False


def estimate_cost(file_path: Path) -> float:
    ext = file_path.suffix.lower()
    base = COST_PER_TEXT_EMBED  # always need one text embed
    if ext in VISION_EXTS:
        base += COST_PER_VISION_CALL
    elif ext in AUDIO_EXTS:
        base += COST_PER_AUDIO_CALL
    return base


@click.command()
@click.option("--dirs", "-d", multiple=True, default=["~/Downloads", "~/Documents"],
              help="Directories to scan (can specify multiple)")
@click.option("--dry-run", is_flag=True, help="Show what would be embedded without doing it")
@click.option("--limit", default=0, type=int, help="Max files to process (0=all)")
@click.option("--skip-existing/--no-skip-existing", default=True,
              help="Skip files already in the database")
def backfill(dirs, dry_run, limit, skip_existing):
    """Bulk-embed existing files into the searchable memory database."""
    console.print("\n[bold cyan]Search Memory Backfill[/bold cyan]")
    console.print(f"Scanning: {', '.join(dirs)}\n")

    files = collect_files(dirs)
    if limit:
        files = files[:limit]

    console.print(f"Found [bold]{len(files)}[/bold] files to process\n")

    if dry_run:
        # Show summary table
        table = Table("Extension", "Count", "Est. Cost/file")
        counts: dict[str, int] = {}
        for f in files:
            ext = f.suffix.lower()
            counts[ext] = counts.get(ext, 0) + 1
        for ext, count in sorted(counts.items()):
            table.add_row(ext, str(count), f"${estimate_cost(Path('x' + ext)):.6f}")
        console.print(table)
        total_cost = sum(estimate_cost(f) for f in files)
        console.print(f"\n[bold]Total estimated cost: ${total_cost:.4f}[/bold]")
        console.print("[yellow]Dry run — no files were embedded.[/yellow]")
        return

    success = 0
    skipped = 0
    failed = 0
    total_cost = 0.0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Embedding files...", total=len(files))

        for f in files:
            progress.update(task, description=f"[cyan]{f.name[:40]}[/cyan]")

            if skip_existing and is_already_embedded(str(f)):
                skipped += 1
                progress.advance(task)
                continue

            try:
                result = asyncio.run(process_file(str(f)))
                collection = get_collection()
                collection.upsert(
                    ids=[result["id"]],
                    documents=[result["document"]],
                    embeddings=[result["embedding"]],
                    metadatas=[result["metadata"]],
                )
                success += 1
                total_cost += estimate_cost(f)
            except Exception as e:
                console.print(f"\n[red]Failed {f.name}: {e}[/red]")
                failed += 1

            progress.advance(task)

    console.print(f"\n[bold green]Done![/bold green]")
    console.print(f"  Ingested: {success}")
    console.print(f"  Skipped:  {skipped}")
    console.print(f"  Failed:   {failed}")
    console.print(f"  Est. API cost: [bold]${total_cost:.4f}[/bold]")


if __name__ == "__main__":
    backfill()
