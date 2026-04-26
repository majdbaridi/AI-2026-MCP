
# Author: Majd Baridi
# Project: AI-2026-MCP (2026)
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

SERVER_URL = "http://localhost:8000/mcp"


async def call_tool(tool_name: str, arguments: dict):
    async with streamable_http_client(SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.call_tool(tool_name, arguments)
            content = result.content[0]

            if hasattr(content, "text"):
                return content.text

            return content


async def process_claim(file_path: str):
    print("1. Agent: read PDF with Google Document AI")
    raw_text = await call_tool("load_document", {"file_path": file_path})

    print("\nRAW TEXT FROM DOC AI:")
    print(raw_text[:900])

    print("\n2. Agent: clean document")
    clean_text = await call_tool("clean_document", {"text": raw_text})

    print("3. Agent: classify document")
    document_type = await call_tool("classify_document", {"text": clean_text})
    print(f"Document type: {document_type}")

    if document_type != "medical_claim":
        return {
            "document_type": document_type,
            "decision": "needs_human_review",
            "reason": "Document is not recognized as a medical claim.",
        }

    print("4. Agent: extract medical claim fields")
    fields = await call_tool(
        "extract_medical_claim_fields",
        {"text": clean_text},
    )

    print("5. Agent: validate claim")
    validation = await call_tool(
        "validate_claim",
        {"fields": fields},
    )

    return {
        "document_type": document_type,
        "extracted_fields": fields,
        "validation": validation,
    }


async def main():
    result = await process_claim("sample_claim.pdf")

    print("\nFINAL RESULT:")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())