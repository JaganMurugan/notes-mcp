import argparse
import asyncio
import json
import sys

from mcp import Client, StdioServerParameters
from mcp.types import TextContent, TextResourceContents


def build_target(url: str | None) -> str | StdioServerParameters:
    if url is not None:
        return url
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "notes_mcp"],
    )


async def run_demo(target: str | StdioServerParameters) -> None:
    async with Client(target) as client:
        # 1. Handshake results (already populated on entering async with)
        print("=== 1. HANDSHAKE ===")
        print("Protocol version:", client.protocol_version)
        print("Server info:", client.server_info)
        print("Capabilities:", client.server_capabilities)

        # 2. Discover tools & inspect generated JSON Schemas
        print("\n=== 2. LIST TOOLS ===")
        tools_result = await client.list_tools()
        for tool in tools_result.tools:
            print(f"- {tool.name} ({tool.title}): {tool.description}")
            print("  input_schema:", json.dumps(tool.input_schema))

        # 3. Call create_note (happy path)
        print("\n=== 3. CALL TOOL: create_note ===")
        created = await client.call_tool(
            "create_note",
            {"title": "First MCP Note", "content": "Built server + client end to end!"},
        )
        print("is_error:", created.is_error)
        print("structured_content:", created.structured_content)
        print("content (for LLMs):", created.content)

        assert not created.is_error and created.structured_content is not None
        note_id = created.structured_content["id"]

        # 4. Call get_note (happy path + expected ToolError path)
        print("\n=== 4. CALL TOOL: get_note ===")
        fetched = await client.call_tool("get_note", {"note_id": note_id})
        print("fetched structured_content:", fetched.structured_content)

        missing = await client.call_tool("get_note", {"note_id": "non-existent-id"})
        print("missing is_error:", missing.is_error)
        if missing.content and isinstance(missing.content[0], TextContent):
            print("missing error text:", missing.content[0].text)

        # 5. Discover & read Resources (static URI + URI template)
        print("\n=== 5. RESOURCES ===")
        resources = await client.list_resources()
        print("Static URIs:", [r.uri for r in resources.resources])

        templates = await client.list_resource_templates()
        print("Templates:", [t.uri_template for t in templates.resource_templates])

        recent = await client.read_resource("notes://recent")
        if isinstance(recent.contents[0], TextResourceContents):
            print("notes://recent ->", recent.contents[0].text)

        single = await client.read_resource(f"notes://{note_id}")
        if isinstance(single.contents[0], TextResourceContents):
            print(f"notes://{note_id} ->\n{single.contents[0].text}")

        # 6. Discover & render Prompts
        print("\n=== 6. PROMPTS ===")
        prompts = await client.list_prompts()
        print("Prompts:", [p.name for p in prompts.prompts])

        rendered = await client.get_prompt("summarize_note", {"note_id": note_id})
        for message in rendered.messages:
            if isinstance(message.content, TextContent):
                print(f"[{message.role}]\n{message.content.text}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo MCP client for notes-mcp.")
    parser.add_argument(
        "--url",
        default=None,
        help="Connect via Streamable HTTP (e.g. http://127.0.0.1:8000/mcp). Omit for stdio.",
    )
    args = parser.parse_args()
    asyncio.run(run_demo(build_target(args.url)))


if __name__ == "__main__":
    main()
