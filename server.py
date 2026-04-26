import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google.api_core.client_options import ClientOptions
from google.cloud import documentai_v1 as documentai
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP(name="Krankenkasse IDP MCP Server")


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing environment variable: {name}")
    return value


@mcp.tool()
def load_document(file_path: str) -> str:
    """Read a PDF with Google Document AI and return extracted text."""
    project_id = required_env("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("DOCUMENT_AI_LOCATION", "eu")
    processor_id = required_env("DOCUMENT_AI_PROCESSOR_ID")

    path = Path(file_path)
    if not path.exists():
        return f"ERROR: File not found: {file_path}"

    if path.suffix.lower() != ".pdf":
        return "ERROR: Only PDF files are supported."

    client = documentai.DocumentProcessorServiceClient(
        client_options=ClientOptions(
            api_endpoint=f"{location}-documentai.googleapis.com"
        )
    )

    processor_name = client.processor_path(project_id, location, processor_id)

    raw_document = documentai.RawDocument(
        content=path.read_bytes(),
        mime_type="application/pdf",
    )

    request = documentai.ProcessRequest(
        name=processor_name,
        raw_document=raw_document,
    )

    result = client.process_document(request=request)
    return result.document.text or "ERROR: No text extracted from Document AI."


@mcp.tool()
def clean_document(text: str) -> str:
    """Normalize extracted text."""
    return " ".join(text.split())


@mcp.tool()
def classify_document(text: str) -> str:
    """Classify the document type."""
    lowered = text.lower()

    claim_keywords = [
        "krankenkasse",
        "leistungsantrag",
        "arztrechnung",
        "behandlung",
        "behandlungsdatum",
        "versichertennummer",
        "rechnungsbetrag",
        "erstattung",
        "diagnose",
    ]

    invoice_keywords = [
        "rechnung",
        "rechnungsnummer",
        "gesamtbetrag",
        "mwst",
        "iban",
    ]

    if any(keyword in lowered for keyword in claim_keywords):
        return "medical_claim"

    if any(keyword in lowered for keyword in invoice_keywords):
        return "invoice"

    return "unknown"


@mcp.tool()
def extract_medical_claim_fields(text: str) -> dict:
    """Extract basic healthcare insurance claim fields."""
    def find(pattern: str):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else None

    return {
        "patient_name": find(r"Versicherter:\s*(.+?)\s*Versichertennummer:"),
        "insurance_number": find(r"Versichertennummer:\s*([A-Z0-9\-]+)"),
        "doctor_name": find(r"Arztpraxis:\s*(.+?)\s*(?:Königsallee|Koenigsallee|Straße|Strasse)"),
        "treatment_date": find(r"Behandlungsdatum:\s*([0-9.]+)"),
        "service": find(r"Leistung:\s*(.+?)\s*Diagnose:"),
        "diagnosis": find(r"Diagnose:\s*(.+?)\s*Rechnungsbetrag:"),
        "amount": find(r"Rechnungsbetrag:\s*([0-9.,]+\s*EUR)"),
    }


@mcp.tool()
def validate_claim(fields: dict) -> dict:
    """Apply simple business validation rules."""
    missing_fields = [
        key for key, value in fields.items()
        if value is None or value == ""
    ]

    amount_value = None
    amount_text = fields.get("amount")

    if amount_text:
        normalized = (
            amount_text.replace("EUR", "")
            .replace(".", "")
            .replace(",", ".")
            .strip()
        )
        try:
            amount_value = float(normalized)
        except ValueError:
            amount_value = None

    needs_review = bool(missing_fields)

    if amount_value is not None and amount_value > 500:
        needs_review = True

    return {
        "missing_fields": missing_fields,
        "amount_value": amount_value,
        "decision": "needs_human_review" if needs_review else "auto_process",
        "reason": (
            "Missing fields or amount above threshold"
            if needs_review
            else "All required fields found and amount below threshold"
        ),
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")