"""
Payment Service Main Entry Point
"""
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from payment_service import PaymentService
from shared.database import db

load_dotenv()

app = FastAPI(title="Payment Service", version="1.0.0")

# Include admin routes
from admin_routes import router as admin_router
app.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class CreateCheckoutRequest(BaseModel):
    user_id: str
    product_id: str
    success_url: str
    cancel_url: str

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_payment_service(session: AsyncSession = Depends(get_db_session)) -> PaymentService:
    return PaymentService(session)

# Routes
@app.post("/checkout")
async def create_checkout(request: CreateCheckoutRequest, service: PaymentService = Depends(get_payment_service)):
    """Create checkout session"""
    result = await service.create_checkout_session(
        request.user_id,
        request.product_id,
        request.success_url,
        request.cancel_url
    )
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/webhook")
async def webhook(request: Request, service: PaymentService = Depends(get_payment_service)):
    """Handle Stripe webhook"""
    payload = await request.body()
    signature = request.headers.get('stripe-signature', '')
    result = await service.handle_webhook(payload, signature)
    return result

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
    uvicorn.run(app, host="0.0.0.0", port=3006)

