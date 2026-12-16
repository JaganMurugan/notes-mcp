from typing import Annotated, TypedDict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from .notes import MAX_TITLE_LENGTH, Note, NoteNotFoundError, NoteStore


class NoteResult(TypedDict):
    id: str
    title: str
    content: str
    created_at: str


def _serialize(note: Note) -> NoteResult:
    return {
        "id": note.id,
        "title": note.title,
        "content": note.content,
        "created_at": note.created_at,
    }


def create_server(store: NoteStore | None = None) -> MCPServer:
    notes = store if store is not None else NoteStore()
    server = MCPServer("notes-mcp", version="0.1.0")

    @server.tool(
        title="Create Note",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False),
    )
    def create_note(
        title: Annotated[
            str,
            Field(min_length=1, max_length=MAX_TITLE_LENGTH, description="Short note title"),
        ],
        content: Annotated[str, Field(description="Full body text of the note")],
    ) -> NoteResult:
        """Save a note and return its ID and creation time."""
        try:
            return _serialize(notes.create(title, content))
        except ValueError as error:
            raise ToolError(str(error)) from error

    @server.tool(
        title="Get Note",
        annotations=ToolAnnotations(read_only_hint=True),
    )
    def get_note(
        note_id: Annotated[str, Field(description="The ID of the note to retrieve")],
    ) -> NoteResult:
        """Read a saved note by its ID."""
        try:
            return _serialize(notes.get(note_id))
        except NoteNotFoundError as error:
            raise ToolError(str(error)) from error

    @server.resource("notes://recent", mime_type="application/json")
    def recent_notes() -> list[NoteResult]:
        """The 20 most recently created notes."""
        return [_serialize(note) for note in notes.list_recent(limit=20)]

    @server.resource("notes://{note_id}", mime_type="text/markdown")
    def read_note_resource(note_id: str) -> str:
        """Read a single note formatted as Markdown by its ID."""
        note = notes.get(note_id)
        return f"# {note.title}\n\n{note.content}\n\n_Created: {note.created_at}_"

    @server.prompt(title="Summarize a Note")
    def summarize_note(
        note_id: Annotated[str, Field(description="The ID of the note to summarize")],
    ) -> str:
        """Generate a concise bullet-point summary of a saved note."""
        note = notes.get(note_id)
        return (
            "Summarize the following note into 3 concise bullet points and "
            "highlight any action items:\n\n"
            f"Title: {note.title}\n\n{note.content}"
        )

    return server
