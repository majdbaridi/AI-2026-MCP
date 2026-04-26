# AI-2026-MCP — Intelligent Document Processing (IDP)

## Overview

This project demonstrates a **simple but realistic Intelligent Document Processing (IDP) workflow** inspired by enterprise use cases in health insurance (Krankenkasse).

The system processes a **medical claim PDF** and performs:

1. Document ingestion
2. Text extraction using Google Document AI
3. Document classification
4. Field extraction
5. Business rule validation
6. Decision: auto-process or human review

---

## Architecture



The following diagram shows the IDP pipeline:

![IDP Architecture](assets/architecture.png)

---

## Tech Stack

- Python
- MCP (Model Context Protocol)
- Google Document AI  
  👉 https://cloud.google.com/document-ai
- Google Cloud SDK (gcloud)
- dotenv

---

## Example Flow

Input: medical claim PDF

Output:

```json
{
  "document_type": "medical_claim",
  "extracted_fields": {
    "patient_name": "Majd Baridi",
    "insurance_number": "KV-88219377",
    "doctor_name": "Dr. Anna Müller",
    "treatment_date": "14.10.2025",
    "service": "Allgemeine Untersuchung",
    "diagnosis": "Rückenschmerzen",
    "amount": "286,40 EUR"
  },
  "validation": {
    "decision": "auto_process"
  }
}