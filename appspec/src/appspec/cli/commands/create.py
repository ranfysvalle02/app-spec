"""Full LLM pipeline command: prompt -> spec -> validate -> seed -> generate."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from appspec.cli.main import console, main, require_llm_credentials


@main.command("create")
@click.argument("prompt")
@click.option("--target", default="python-fastapi", help="Code generation target")
@click.option("--output", "-o", default=None, help="Output directory (default: derived from slug)")
@click.option("--model", default=None,
              help="LLM model string (default: $APPSPEC_MODEL or gemini/gemini-2.5-flash)")
@click.option("--run", is_flag=True, help="Run docker compose up after generation")
@click.option("--dry-run", is_flag=True, help="Show what would be generated without writing files")
@click.option("--no-seed", is_flag=True, help="Skip seed data generation")
@click.option("--no-plan", is_flag=True,
              help="Skip the planning step and generate the spec in one LLM call")
@click.option("--plan-out", "plan_out", default=None, type=click.Path(dir_okay=False),
              help="Write the generated plan to this JSON file and stop, so you can edit it")
@click.option("--plan", "plan_path", default=None, type=click.Path(exists=True, dir_okay=False),
              help="Build from a (possibly edited) plan JSON file instead of planning again")
def create(prompt: str, target: str, output: str | None, model: str | None, run: bool,
           dry_run: bool, no_seed: bool, no_plan: bool, plan_out: str | None,
           plan_path: str | None):
    """Generate a full app from a natural language description."""
    import asyncio

    if plan_path and (plan_out or no_plan):
        console.print("[red]--plan can't be combined with --plan-out or --no-plan.[/red]")
        sys.exit(2)

    try:
        from appspec.llm import create_plan, create_sample_data, create_spec
        from appspec.llm.client import check_litellm, resolve_model
        check_litellm()
    except ImportError:
        console.print(
            "[red]LLM support requires litellm.[/red]\n"
            "Install with: [bold]pip install appspec\\[llm][/bold]"
        )
        sys.exit(1)

    plan = _load_plan(plan_path) if plan_path else None

    model = resolve_model(model)
    require_llm_credentials(model)

    console.print(f"\n[bold]Creating app from:[/bold] {prompt}")
    console.print(f"[dim]Model: {model} | Target: {target}[/dim]\n")

    # One loop for every LLM call: litellm's async logging worker binds to the
    # first loop and warns about unawaited coroutines if a second one is used.
    loop = asyncio.new_event_loop()
    try:
        if plan is None and not no_plan:
            plan = _run_plan(loop, create_plan, prompt, model)
            if plan_out:
                Path(plan_out).write_text(plan.model_dump_json(indent=2) + "\n", encoding="utf-8")
                console.print(f"\n[green]Wrote plan to {plan_out}[/green]")
                console.print(f'Edit it, then run: [bold]appspec create "{prompt}" --plan {plan_out}[/bold]')
                return
        spec = _run_create(loop, create_spec, create_sample_data, prompt, model, no_seed, plan)
    finally:
        loop.close()

    _write_outputs(spec, target, output, run, dry_run)


def _load_plan(path: str):
    from pydantic import ValidationError

    from appspec.llm.planning import AppPlan, check_plan, normalize_plan

    try:
        plan = normalize_plan(AppPlan.model_validate_json(Path(path).read_text(encoding="utf-8")))
    except (ValidationError, ValueError) as e:
        console.print(f"[red]Could not read plan {path}:[/red] {e}")
        sys.exit(1)
    problems = check_plan(plan)
    if problems:
        console.print(f"[red]The plan in {path} needs fixes:[/red]")
        for p in problems:
            console.print(f"  [red]-[/red] {p}")
        sys.exit(1)
    return plan


def _run_plan(loop, create_plan, prompt: str, model: str):
    with console.status("[bold green]Planning the app...") as status:
        try:
            plan = loop.run_until_complete(create_plan(
                prompt, model=model,
                on_progress=lambda msg: status.update(f"[bold green]{msg}..."),
            ))
        except Exception as e:  # noqa: BLE001 - CLI boundary for provider errors
            console.print(f"[red]Planning failed:[/red] {e}")
            sys.exit(1)

    console.print(f"[green]Plan:[/green] {plan.app_name} — {len(plan.entities)} entities")
    for ent in plan.entities:
        console.print(f"  [dim]{ent.name}: {', '.join(f.name for f in ent.fields)}[/dim]")
    return plan


def _run_create(loop, create_spec, create_sample_data, prompt: str, model: str, no_seed: bool,
                plan=None):
    with console.status("[bold green]Generating AppSpec via LLM...") as status:
        try:
            spec = loop.run_until_complete(create_spec(
                prompt, model=model, plan=plan,
                on_progress=lambda msg: status.update(f"[bold green]{msg}..."),
            ))
        except Exception as e:  # noqa: BLE001 - CLI boundary for provider errors
            console.print(f"[red]LLM generation failed:[/red] {e}")
            sys.exit(1)

    console.print(f"[green]Generated spec:[/green] {spec.app_name} ({spec.slug})")
    console.print(f"  Entities: {len(spec.entities)}, Endpoints: {len(spec.endpoints)}")
    if spec.metadata.get("spec_source") == "plan":
        console.print("[yellow]The model's spec kept failing checks, so it was built "
                      "directly from the plan.[/yellow]")

    from appspec.validation import validate as run_validate

    result = run_validate(spec)
    if not result.valid:
        console.print(f"\n[red]Validation failed:[/red] {result.summary()}")
        for issue in result.errors:
            console.print(f"  [red]ERROR[/red] {issue.path}: {issue.message}")
        sys.exit(1)
    console.print("[green]Validation passed.[/green]")

    if not no_seed:
        with console.status("[bold green]Generating seed data..."):
            try:
                from appspec.models import AppSpec as AppSpecModel
                seed_data = loop.run_until_complete(create_sample_data(spec, model=model))
                if seed_data:
                    data = spec.to_dict()
                    data["sample_data"] = seed_data
                    spec = AppSpecModel.from_dict(data)
                    total_docs = sum(len(docs) for docs in seed_data.values())
                    console.print(f"[green]Seed data:[/green] {total_docs} documents across {len(seed_data)} collections")
            except Exception as e:  # noqa: BLE001 - optional seed step fallback
                console.print(f"[yellow]Seed data generation failed ({e}), continuing without.[/yellow]")
    return spec


def _write_outputs(spec, target: str, output: str | None, run: bool, dry_run: bool) -> None:
    import subprocess

    if dry_run:
        from appspec.generation.composer import compose_full_project
        code_files = compose_full_project(spec, target)
        console.print(f"\n[bold]Dry run — would generate {len(code_files)} files:[/bold]")
        for fp in sorted(code_files):
            console.print(f"  [dim]{fp}[/dim]")
        console.print(f"\nOutput directory: {output or spec.slug}")
        return

    output_dir = Path(output) if output else Path(spec.slug)
    output_dir.mkdir(parents=True, exist_ok=True)

    from appspec.compiler import compile_to_folder

    appspec_dir = output_dir / "appspec"
    compile_to_folder(spec, appspec_dir)
    console.print(f"[green]Wrote appspec/ to {appspec_dir}[/green]")

    from appspec.generation.composer import compose_full_project

    code_files = compose_full_project(spec, target)
    for filepath, content in code_files.items():
        full_path = output_dir / filepath
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")

    console.print(
        f"[green]Generated {len(code_files)} files with target "
        f"[bold]{target}[/bold] → {output_dir}[/green]"
    )

    console.print(f"\n[bold green]Project ready at {output_dir}/[/bold green]")
    for fp in sorted(code_files):
        console.print(f"  [dim]{fp}[/dim]")

    is_standalone = False
    try:
        from appspec.generation.registry import get_registry
        is_standalone = bool(getattr(get_registry().get(target), "standalone", False))
    except KeyError:
        pass

    if is_standalone:
        if run:
            console.print(
                "\n[yellow]--run has no effect for a static, no-backend stack "
                "(there is no server to start).[/yellow]"
            )
        console.print("\nNext steps:")
        console.print(f"  cd {output_dir}")
        console.print("  python3 -m http.server 8000   [dim]# or any static host[/dim]")
        console.print("  open http://localhost:8000")
        console.print(
            "\n[dim]Create an m-stash app at https://m-stash.com, add this origin to its "
            "Allowed browser origins, then paste the pk_ key on the setup screen. "
            "See README.md.[/dim]"
        )
        return

    if run:
        console.print("\n[bold]Starting docker compose...[/bold]")
        try:
            subprocess.run(
                ["docker", "compose", "up", "--build", "-d"],
                cwd=str(output_dir),
                check=True,
            )
            console.print("\n[bold green]App running at http://localhost:8000[/bold green]")
            console.print("  API docs: http://localhost:8000/docs")
            console.print("  Health:   http://localhost:8000/health")
        except FileNotFoundError:
            console.print("[red]docker compose not found. Install Docker Desktop.[/red]")
        except subprocess.CalledProcessError as e:
            console.print(f"[red]docker compose failed (exit {e.returncode})[/red]")
    else:
        console.print("\nNext steps:")
        console.print(f"  cd {output_dir}")
        console.print("  docker compose up --build")
