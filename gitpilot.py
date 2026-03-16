import asyncio
import subprocess
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Optional

import typer
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

app = typer.Typer(help="Natural language Git assistant powered by an MCP server.")


class GitMCPClient:
    """
    Minimal MCP client wrapper for talking to the local MCP Git server.

    Assumes there is an MCP tool on the server that:
      - Is named 'git_suggest_command' (adjust as needed)
      - Accepts an argument 'prompt: str'
      - Returns a string with the Git command to run
    """

    def __init__(self) -> None:
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def connect(self, server_script: Path) -> None:
        """
        Start the MCP server (mcp_server.py) over stdio and initialize a session.
        """
        server_path = server_script.resolve()

        server_params = StdioServerParameters(
            command=sys.executable,  # Use the same Python interpreter
            args=[str(server_path)],  # Run: python mcp_server.py
            env=None,
        )

        stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        stdio, write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(ClientSession(stdio, write))

        await self.session.initialize()

    async def get_suggested_command(self, prompt: str) -> str:
        """
        Send the user's natural language prompt to the MCP server and
        return the suggested Git command as a plain string.
        """
        if self.session is None:
            raise RuntimeError("MCP session is not initialized. Call connect() first.")

        result = await self.session.call_tool(
            "git_suggest_command",
            {"prompt": prompt},
        )

        content = getattr(result, "content", result)

        if isinstance(content, list) and content:
            first = content[0]
            text = getattr(first, "text", str(first))
        else:
            text = str(content)

        return text.strip()

    async def close(self) -> None:
        await self.exit_stack.aclose()


def execute_git_command_locally(command: str) -> int:
    """
    Execute the suggested Git command on the local machine in the current
    working directory (where you ran gitpilot), so the branch/commit applies
    to the repo you're in.
    """
    cwd = Path.cwd()
    typer.echo(f"\nExecuting in {cwd}: {command}\n")
    try:
        completed = subprocess.run(
            command,
            shell=True,  # Let PowerShell / cmd interpret the command string
            check=False,
            cwd=cwd,
        )
        return completed.returncode
    except Exception as exc:
        typer.echo(f"Error executing command: {exc}", err=True)
        return 1


@app.command()
def run(prompt: str = typer.Argument(..., help="Describe what you want Git to do.")) -> None:
    """
    Send a natural language prompt to the MCP server, show the suggested command,
    and optionally execute it locally.
    """

    async def main_async() -> None:
        # Locate the MCP server script in the same directory as this file
        server_script = Path(__file__).with_name("mcp_server.py")

        if not server_script.exists():
            typer.echo(f"Could not find MCP server script at: {server_script}", err=True)
            raise typer.Exit(code=1)

        client = GitMCPClient()
        try:
            # Connect to the MCP server
            await client.connect(server_script)

            # Get suggested Git command from MCP server
            suggested_command = await client.get_suggested_command(prompt)

            if not suggested_command:
                typer.echo("MCP server did not return a command.", err=True)
                raise typer.Exit(code=1)

            typer.echo("\nSuggested Git command:\n")
            typer.echo(suggested_command)

            # Ask user to confirm execution
            if typer.confirm("\nDo you want to execute this command?", default=False):
                exit_code = execute_git_command_locally(suggested_command)
                if exit_code != 0:
                    typer.echo(f"Command exited with code {exit_code}", err=True)
            else:
                typer.echo("\nCommand NOT executed.")
        finally:
            await client.close()

    asyncio.run(main_async())


if __name__ == "__main__":
    app()