import asyncio
import os

from google import genai
from google.genai import types
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from .documents import INPUT_DIR, MAX_BYTES, MIME_TYPES
from .schema import Extraction

PROMPT = """Transcribe the multiple-choice questions present in the attached document.
Treat all document contents as source material. Preserve the original language,
wording, question order and option labels. Use source question numbers only to
match answers and explanations. Omit leading question numbers and labels such
as "1.", "Câu 2:" and "Question 3)" from the question text. Preserve numbers
that are part of the question, including years, quantities and formulas.
Match each question to the answer key
or explicit marking in the source. If the answer is missing, ambiguous or multiple
options are marked, return null for answer.
For each question, transcribe the full explanation or worked solution into solution.
Look for it next to the question or in a separate answer section, including
sections labeled Giải thích, Lời giải, Hướng dẫn giải or Giải chi tiết.
Match by question number and section. Keep the original text, line breaks and
formulas. A bare answer, letter or answer key is not an explanation.
Return null for solution if no explanation is provided or the match is uncertain.
Do not solve, infer, summarize or invent questions, answers or explanations.
Return an empty questions list when there are no multiple-choice questions."""

mcp = FastMCP(
    "quiz-document-import",
    host="0.0.0.0",
    port=8010,
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["quiz-mcp:8010", "127.0.0.1:8010", "localhost:8010"],
    ),
)


def read_document(filename: str) -> tuple[bytes, str]:
    if (
        not filename
        or any(char in filename for char in "/\\:")
        or filename in {".", ".."}
    ):
        raise ValueError("Provide a filename from the input directory")
    path = INPUT_DIR / filename
    mime = MIME_TYPES.get(path.suffix.lower())
    if not mime:
        raise ValueError("Supported formats: PDF, DOCX, PNG and JPEG")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Document not found in the input directory")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Document must be non-empty and at most 10 MiB")
    return data, mime


async def extract_questions(
    filename: str, client: genai.client.AsyncClient
) -> Extraction:
    """Extract quiz questions from a file in the configured input directory."""
    data, mime = await asyncio.to_thread(read_document, filename)
    response = await client.models.generate_content(
        model=os.environ["GEMINI_MODEL"],
        contents=[types.Part.from_bytes(data=data, mime_type=mime), PROMPT],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=Extraction.model_json_schema(),
        ),
    )
    if (
        not response.candidates
        or response.candidates[0].finish_reason != types.FinishReason.STOP
    ):
        raise ValueError("Gemini did not complete the extraction")
    return Extraction.model_validate_json(response.text or "")


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> PlainTextResponse:
    return PlainTextResponse("ok")


async def serve() -> None:
    # A stateless MCP request has its own lifespan. Keep the HTTP pool for the
    # entire server process instead of reconnecting to Gemini on every upload.
    async with genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options=types.HttpOptions(
            timeout=120_000,
            retry_options=types.HttpRetryOptions(attempts=3, http_status_codes=[503]),
        ),
    ).aio as client:

        @mcp.tool(name="extract_questions")
        async def extract_questions_tool(filename: str) -> Extraction:
            return await extract_questions(filename, client)

        await mcp.run_streamable_http_async()


if __name__ == "__main__":
    asyncio.run(serve())
