
import json
import httpx
import os

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5:3b"


async def ask_ai(agent_name, instruction, data):

    prompt = f"""
    You are {agent_name}, an AI logistics assistant.

    Your task:
    {instruction}

    Shipment information:
    {json.dumps(data, indent=2)}

    Return only valid JSON.
    Do not invent missing shipment information.
    Use null when information is unavailable.
    """

    async with httpx.AsyncClient(timeout=180) as client:

        response = await client.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "format": "json",
                "stream": False,
                "options": {
                    "temperature": 0
                }
            }
        )

        response.raise_for_status()

        result = response.json()

        return json.loads(
            result["message"]["content"]
        )


# AGENT 1: EXTRACTION

async def extraction_agent(data):

    return await ask_ai(
        "Document Extraction Agent",
        """
        Extract these fields from the supplied
        invoice or packing list text:

        document_type,
        invoice_number,
        exporter,
        importer,
        product,
        quantity,
        weight_kg,
        total_value,
        currency,
        missing_fields.

        Never guess missing values.
        """,
        data
    )


# AGENT 2: VALIDATION

async def validation_agent(data):

    invoice = data.get("invoice", {})
    packing = data.get("packing_list", {})

    issues = []

    invoice_weight = invoice.get("weight_kg")
    packing_weight = packing.get("weight_kg")

    if invoice_weight is not None and packing_weight is not None:

        if invoice_weight != packing_weight:
            issues.append({
                "field": "weight_kg",
                "invoice_value": invoice_weight,
                "packing_value": packing_weight,
                "issue": "Weight mismatch"
            })

    invoice_number = invoice.get("invoice_number")
    packing_number = packing.get("invoice_number")

    if invoice_number and packing_number:
        if invoice_number != packing_number:
            issues.append({
                "field": "invoice_number",
                "issue": "Invoice number mismatch"
            })

    return {
        "agent": "Validation Agent",
        "status": "issues_found" if issues else "passed",
        "issues": issues,
        "requires_human_review": bool(issues)
    }


# AGENT 3: EXCEPTION

async def exception_agent(data):

    issues = data.get("issues", [])

    if not issues:
        return {
            "agent": "Exception Agent",
            "exception_found": False,
            "message": "No exception detected",
            "suggested_action": "Continue normal workflow"
        }

    return await ask_ai(
        "Exception Management Agent",
        """
        Explain the shipment issues.
        For every issue suggest:

        issue_summary,
        reason,
        suggested_action,
        responsible_role,
        priority.

        Do not claim that an action was completed.
        Only suggest actions.
        """,
        data
    )


# AGENT 4: RISK

async def risk_agent(data):

    score = 0
    factors = []

    issues = data.get("issues", [])
    missing_docs = data.get("missing_documents", [])

    for issue in issues:
        score += 25
        factors.append(str(issue))

    for document in missing_docs:
        score += 15
        factors.append("Missing document: " + str(document))

    score = min(score, 100)

    if score >= 70:
        level = "HIGH"
    elif score >= 35:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "agent": "Risk Assessment Agent",
        "risk_score": score,
        "risk_level": level,
        "risk_factors": factors,
        "advisory_only": True
    }


# MAIN AI ORCHESTRATOR

async def run_all_agents(data):

    extraction = await extraction_agent(data)

    validation_input = {
        **data,
        "extraction": extraction
    }

    validation = await validation_agent(
        validation_input
    )

    issues = validation["issues"]

    exception = await exception_agent({
        "issues": issues
    })

    risk = await risk_agent({
        "issues": issues,
        "missing_documents": data.get(
            "missing_documents", []
        )
    })

    return {
        "shipment_id": data.get("shipment_id"),
        "extraction_agent": extraction,
        "validation_agent": validation,
        "exception_agent": exception,
        "risk_agent": risk
    }
