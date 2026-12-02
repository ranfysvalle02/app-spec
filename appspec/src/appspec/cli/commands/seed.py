"""Seed-data generation command: appspec seed."""

from __future__ import annotations

import sys

import click

from appspec.cli.main import (
    _load_spec,
    atomic_write_text,
    console,
    main,
    require_llm_credentials,
)


@main.command("seed")
@click.option("--model", default=None,
              help="LLM model string (default: $APPSPEC_MODEL or gemini/gemini-2.5-flash)")
@click.option("--dry-run", is_flag=True,
              help="Print generated seed data without writing appspec.json")
@click.option("--stdout", "to_stdout", is_flag=True,
              help="Print seed JSON to stdout instead of updating appspec.json")
def seed(model: str | None, dry_run: bool, to_stdout: bool):
    """Generate realistic sample data for the current spec.

    Writes the result into ``sample_data`` of ``appspec.json`` (atomically),
    backfilling reference fields so generated apps seed without foreign-key
    violations. Use ``--dry-run`` or ``--stdout`` to inspect without saving.
    """
    import asyncio
    import json

    try:
        from appspec.llm import create_sample_data
        from appspec.llm.client import check_litellm, resolve_model
        check_litellm()
    except ImportError:
        console.print(
            "[red]Seed generation requires litellm.[/red]\n"
            "Install with: [bold]pip install appspec\\[llm][/bold]"
        )
        sys.exit(1)

    spec, folder = _load_spec()
    model = resolve_model(model)
    require_llm_credentials(model)

    with console.status("[bold green]Generating seed data via LLM..."):
        try:
            seed_data = asyncio.run(create_sample_data(spec, model=model))
        except Exception as e:  # noqa: BLE001 - surface provider errors cleanly
            console.print(f"[red]Seed generation failed:[/red] {e}")
            sys.exit(1)

    total = sum(len(docs) for docs in seed_data.values())
    console.print(
        f"[green]Generated {total} documents across "
        f"{len(seed_data)} collections.[/green]"
    )

    if to_stdout:
        click.echo(json.dumps(seed_data, indent=2, default=str))
        return

    if dry_run:
        for collection, docs in seed_data.items():
            console.print(f"  [cyan]{collection}[/cyan]: {len(docs)} documents")
        console.print("\n[dim]Dry run — appspec.json not modified.[/dim]")
        return

    from appspec.models import AppSpec

    data = spec.to_dict()
    data["sample_data"] = seed_data
    updated = AppSpec.from_dict(data)

    spec_path = folder / "appspec.json"
    atomic_write_text(spec_path, updated.to_json() + "\n")
    console.print(f"\n[green]Wrote seed data to {spec_path}[/green]")
