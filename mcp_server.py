from mcp.server.fastmcp import FastMCP
from openai import OpenAI
from dotenv import load_dotenv
import os


load_dotenv()

mcp = FastMCP("GitPilot")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


@mcp.tool()
def git_suggest_command(prompt: str) -> str:
    """
    Use an LLM to convert a natural language prompt into a single Git command.
    The server only suggests; the CLI is responsible for executing the command.
    """
    system_prompt = """
    You are an expert Git assistant.

    Convert the user's request into exactly one Git command that best accomplishes
    their goal. The command should be safe, non-interactive, and follow best
    practices.

    General requirements:
    - Output only the Git command (no backticks, no explanations).
    - Never call python, pip, gitpilot.py, mcp_server.py, or any MCP/LLM processes.
    - Do not generate commands that open an editor or require extra interactive
    input (for example, always include -m for git commit).
    - If more than one step is clearly required, combine them with && in a single line.

    Branch creation rules:
    - When the user asks to create a new branch, you MUST use a command that both
    creates AND switches to the branch.
    - Prefer:
    - git checkout -b <branch-name>
    - or: git switch -c <branch-name>
    - Do NOT use 'git branch <name>' alone for such requests.

    Examples:
    - User: "create a new branch called login-feature"
    Assistant: git checkout -b login-feature
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    )

    return response.choices[0].message.content.strip()


if __name__ == "__main__":
    # Run as an MCP stdio server over stdin/stdout
    mcp.run(transport="stdio")

from mcp.server.fastmcp import FastMCP
from openai import OpenAI
from dotenv import load_dotenv
import os


load_dotenv()

mcp = FastMCP("GitPilot")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


@mcp.tool()
def git_suggest_command(prompt: str) -> str:
    system_prompt = """
    You are an expert Git assistant.
    Convert the user's request into exactly one Git command that best accomplishes
    their goal. The command should be safe, non-interactive, and follow best
    practices.
    General requirements:
    - Output only the Git command (no backticks, no explanations).
    - Never call python, pip, gitpilot.py, mcp_server.py, or any MCP/LLM processes.
    - Do not generate commands that open an editor or require extra interactive
    input (for example, always include -m for git commit).
    - If more than one step is clearly required, combine them with && in a single line.
    Branch creation rules:
    - When the user asks to create a new branch, you MUST use a command that both
    creates AND switches to the branch.
    - Prefer:
    - git checkout -b <branch-name>
    - or: git switch -c <branch-name>
    - Do NOT use 'git branch <name>' alone for such requests.
    Examples:
    - User: "create a new branch called login-feature"
    Assistant: git checkout -b login-feature
    """

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    )

    return response.choices[0].message.content.strip()


if __name__ == "__main__":
    # Run as an MCP stdio server over stdin/stdout
    mcp.run(transport="stdio")