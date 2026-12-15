from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .notes import NoteNotFoundError, NoteStore


def create_server(store: NoteStore | None = None) -> MCPServer:
    notes = store or NoteStore()
    server = MCPServer("notes-mcp")

    @server.tool()
    def create_note(title: str, content: str) -> dict[str, str]:
        """Save a note and return its ID and creation time."""
        try:
            note = notes.create(title, content)
        except ValueError as error:
            raise ToolError(str(error)) from error
        return {
            "id": note.id,
            "title": note.title,
            "content": note.content,
            "created_at": note.created_at,
        }

    @server.tool()
    def get_note(note_id: str) -> dict[str, str]:
        """Read a saved note by its ID."""
        try:
            note = notes.get(note_id)
        except NoteNotFoundError as error:
            raise ToolError(str(error)) from error
        return {
            "id": note.id,
            "title": note.title,
            "content": note.content,
            "created_at": note.created_at,
        }

    return server
