"""CLI helper — Django-style."""
import subprocess
import sys

import click
import uvicorn


@click.group()
def cli():
    """PH EVENTZ management commands."""


@cli.command("run")
@click.option("--host", default="0.0.0.0", help="Bind host")
@click.option("--port", default=8000, type=int, help="Bind port")
@click.option("--reload/--no-reload", default=True, help="Auto-reload")
def run(host: str, port: int, reload: bool):
    """Start the dev server."""
    uvicorn.run("main:app", host=host, port=port, reload=reload)


@cli.group("db")
def db_group():
    """Database commands."""


@db_group.command("init")
def db_init():
    """Run all migrations."""
    subprocess.run(["alembic", "upgrade", "head"], check=True)


@db_group.command("revision")
@click.argument("message")
def db_revision(message: str):
    """Autogenerate a new migration."""
    subprocess.run(
        ["alembic", "revision", "--autogenerate", "-m", message], check=True
    )


@db_group.command("seed")
def db_seed():
    """Seed default data."""
    subprocess.run([sys.executable, "seed.py"], check=True)


@db_group.command("reset")
@click.confirmation_option(prompt="Drop ALL tables and re-run migrations?")
def db_reset():
    """Drop everything and re-migrate."""
    subprocess.run(["alembic", "downgrade", "base"], check=True)
    subprocess.run(["alembic", "upgrade", "head"], check=True)


if __name__ == "__main__":
    cli()