from __future__ import annotations

import typer

from norma_search import __version__

cli = typer.Typer(help="norma-search development CLI.", no_args_is_help=True)


@cli.callback()
def root() -> None:
    """Run norma-search development commands."""


@cli.command()
def version() -> None:
    """Print the installed norma-search version."""
    typer.echo(__version__)


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
