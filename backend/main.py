
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from ai_agents import run_all_agents
from pydantic import BaseModel
from typing import Optional
from fastapi import HTTPException

app = FastAPI()


class AIShipmentRequest(BaseModel):

    shipment_id: str

    invoice: dict = {}

    packing_list: dict = {}

    document_text: Optional[str] = None

    missing_documents: list = []


@app.post("/ai/analyze")
async def analyze_shipment(data: AIShipmentRequest):

    try:

        result = await run_all_agents(
            data.model_dump()
        )

        return {
            "success": True,
            "ai_analysis": result
        }

    except Exception as e:

        raise HTTPException(
            status_code=503,
            detail=f"AI analysis failed: {str(e)}"
        )


# Allow requests from Chrome Extension during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

class ShipmentData(BaseModel):
    shipment_id: str
    details: str

@app.get("/")
def home():
    return {"message": "CargoPilot Backend Connected"}

@app.post("/extension/capture")
async def capture_shipment(data: ShipmentData):

    return {
        "success": True,
        "message": "Shipment information received!",
        "shipment_id": data.shipment_id,
        "details": data.details
    }
