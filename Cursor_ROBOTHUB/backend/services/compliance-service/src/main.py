"""
Compliance Service Main Entry Point
"""
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from compliance_service import ComplianceService
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from shared.database import db

load_dotenv()

app = FastAPI(title="Compliance Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class InitiateKYCRequest(BaseModel):
    user_id: str
    kyc_data: dict

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_compliance_service(session: AsyncSession = Depends(get_db_session)) -> ComplianceService:
    return ComplianceService(session)

# Routes
@app.post("/kyc/initiate")
async def initiate_kyc(request: InitiateKYCRequest, service: ComplianceService = Depends(get_compliance_service)):
    """Initiate KYC verification"""
    result = await service.initiate_kyc(request.user_id, request.kyc_data)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/aml/check/{user_id}")
async def perform_aml_check(user_id: str, service: ComplianceService = Depends(get_compliance_service)):
    """Perform AML check"""
    result = await service.perform_aml_check(user_id)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.get("/users/{user_id}/compliance-status")
async def get_compliance_status(user_id: str, service: ComplianceService = Depends(get_compliance_service)):
    """Get compliance status for a user"""
    status = await service.get_compliance_status(user_id)
    return status

@app.get("/health")
async def health():
    """Health check"""
    db_healthy = await db.health_check()
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected"
    }

# Startup
@app.on_event("startup")
async def startup():
    await db.initialize()

@app.on_event("shutdown")
async def shutdown():
    await db.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3010)

