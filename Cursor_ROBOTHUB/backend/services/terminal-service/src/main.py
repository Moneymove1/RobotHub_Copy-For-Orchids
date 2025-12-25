"""
Terminal Service
Manages MT5 terminal sessions via Guacamole integration
"""
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
import asyncpg
import aiohttp
import os
import logging
import secrets
import hashlib
import json
from redis import asyncio as aioredis

from backend.shared.middleware import get_current_user
from backend.shared.entitlements_service import (
    EntitlementsService, EntitlementScope
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Terminal Service",
    description="API for managing MT5 terminal sessions via Guacamole",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
GUAC_API_BASE = os.getenv("GUAC_API_BASE", "http://guacamole:8080/guacamole")
GUAC_PUBLIC_BASE = os.getenv("GUAC_PUBLIC_BASE", "https://hub.domain.com/guac")
GUAC_SVC_USER = os.getenv("GUAC_SVC_USER", "guac_service")
GUAC_SVC_PASS = os.getenv("GUAC_SVC_PASS", "")
SESSION_TTL_MINUTES = int(os.getenv("SESSION_TTL_MINUTES", "10"))
HANDOFF_TTL_SECONDS = int(os.getenv("HANDOFF_TTL_SECONDS", "60"))

# Global connections
db_pool = None
redis_client = None


@app.on_event("startup")
async def startup():
    global db_pool, redis_client
    
    db_pool = await asyncpg.create_pool(
        os.getenv("DATABASE_URL", "postgresql://robothub:robothub@localhost:5432/robothub"),
        min_size=5,
        max_size=20
    )
    
    redis_client = await aioredis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379"),
        encoding="utf-8",
        decode_responses=True
    )
    
    logger.info("Terminal service started")


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()
    if redis_client:
        await redis_client.close()


def get_entitlements_service():
    return EntitlementsService(db_pool)


def hash_token(token: str) -> str:
    """Hash a token for storage"""
    return hashlib.sha256(token.encode()).hexdigest()


class GuacamoleClient:
    """Client for Guacamole API interactions"""
    
    def __init__(self):
        self.base_url = GUAC_API_BASE
        self.username = GUAC_SVC_USER
        self.password = GUAC_SVC_PASS
    
    async def create_auth_token(self) -> str:
        """Get authentication token from Guacamole"""
        url = f"{self.base_url}/api/tokens"
        
        async with aiohttp.ClientSession() as session:
            data = aiohttp.FormData()
            data.add_field('username', self.username)
            data.add_field('password', self.password)
            
            async with session.post(url, data=data) as resp:
                if resp.status != 200:
                    raise HTTPException(
                        status_code=502,
                        detail="Failed to authenticate with Guacamole"
                    )
                
                result = await resp.json()
                auth_token = result.get('authToken')
                
                if not auth_token:
                    raise HTTPException(
                        status_code=502,
                        detail="No auth token in Guacamole response"
                    )
                
                return auth_token
    
    def build_client_url(self, auth_token: str, connection_id: str) -> str:
        """Build the Guacamole client URL"""
        # URL format: /guac/#/client/connectionId?token=authToken
        encoded_conn = connection_id.replace('/', '%2F')
        return f"{GUAC_PUBLIC_BASE}/#/client/{encoded_conn}?token={auth_token}"


guac_client = GuacamoleClient()


# Request/Response Models
class CreateSessionResponse(BaseModel):
    session_id: str
    expires_at: datetime
    handoff_url: str


class SessionStatusResponse(BaseModel):
    session_id: str
    state: str
    created_at: datetime
    expires_at: datetime


# Endpoints
@app.post("/api/terminal/session", response_model=CreateSessionResponse)
async def create_terminal_session(
    request: Request,
    current_user: dict = Depends(get_current_user),
    entitlements: EntitlementsService = Depends(get_entitlements_service)
):
    """Create a new terminal session"""
    user_id = current_user['id']
    
    # Check entitlements
    has_access = await entitlements.user_has_any_scope(
        user_id,
        [EntitlementScope.TERMINAL, EntitlementScope.ROBOT, EntitlementScope.VIP]
    )
    
    if not has_access:
        raise HTTPException(
            status_code=403,
            detail="Terminal access requires Robot or VIP subscription"
        )
    
    # Find user's VM
    async with db_pool.acquire() as conn:
        vm = await conn.fetchrow("""
            SELECT id, guac_connection_id, status
            FROM vms
            WHERE owner_user_id = $1 AND status = 'running'
            ORDER BY created_at DESC
            LIMIT 1
        """, user_id)
        
        if not vm:
            raise HTTPException(
                status_code=404,
                detail="No active VM available. Please contact support."
            )
        
        if not vm['guac_connection_id']:
            raise HTTPException(
                status_code=500,
                detail="VM not properly configured for terminal access"
            )
        
        # Create session
        expires_at = datetime.utcnow() + timedelta(minutes=SESSION_TTL_MINUTES)
        nonce = secrets.token_hex(16)
        
        session = await conn.fetchrow("""
            INSERT INTO guac_sessions (
                user_id, vm_id, purpose, state, 
                client_ip, user_agent, expires_at
            ) VALUES ($1, $2, 'terminal', 'created', $3, $4, $5)
            RETURNING id, created_at
        """, 
            user_id, 
            vm['id'], 
            request.client.host if request.client else None,
            request.headers.get('user-agent'),
            expires_at
        )
        
        session_id = str(session['id'])
        
        # Get Guacamole auth token
        try:
            auth_token = await guac_client.create_auth_token()
        except Exception as e:
            logger.error(f"Failed to get Guacamole token: {e}")
            raise HTTPException(
                status_code=502,
                detail="Terminal service temporarily unavailable"
            )
        
        # Store handoff data in Redis (one-time use)
        handoff_data = {
            'auth_token': auth_token,
            'connection_id': vm['guac_connection_id'],
            'user_id': user_id,
            'session_id': session_id,
        }
        
        redis_key = f"guac:handoff:{session_id}:{nonce}"
        await redis_client.setex(
            redis_key,
            HANDOFF_TTL_SECONDS,
            json.dumps(handoff_data)
        )
        
        # Update session with token hash
        await conn.execute("""
            UPDATE guac_sessions
            SET state = 'issued', guac_token_hash = $1
            WHERE id = $2
        """, hash_token(auth_token), session_id)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, ip, payload_json)
            VALUES ($1, 'TERMINAL_SESSION_CREATE', 'guac_session', $2, $3, $4)
        """, user_id, session_id, request.client.host if request.client else None, 
            {'vm_id': str(vm['id'])})
        
        handoff_url = f"/terminal/handoff?sid={session_id}&nonce={nonce}"
        
        return CreateSessionResponse(
            session_id=session_id,
            expires_at=expires_at,
            handoff_url=handoff_url
        )


@app.get("/terminal/handoff")
async def terminal_handoff(
    sid: str,
    nonce: str,
    current_user: dict = Depends(get_current_user)
):
    """Exchange handoff token for Guacamole redirect"""
    user_id = current_user['id']
    
    # Get session from DB
    async with db_pool.acquire() as conn:
        session = await conn.fetchrow("""
            SELECT id, user_id, vm_id, state, expires_at
            FROM guac_sessions
            WHERE id = $1
        """, sid)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Not your session")
        
        if session['expires_at'] < datetime.utcnow():
            raise HTTPException(status_code=403, detail="Session expired")
        
        # Get handoff data from Redis (one-time consume)
        redis_key = f"guac:handoff:{sid}:{nonce}"
        payload = await redis_client.get(redis_key)
        
        if not payload:
            raise HTTPException(
                status_code=403,
                detail="Invalid or expired handoff token"
            )
        
        # Delete immediately (one-time use)
        await redis_client.delete(redis_key)
        
        data = json.loads(payload)
        client_url = guac_client.build_client_url(
            data['auth_token'],
            data['connection_id']
        )
        
        # Update session state
        await conn.execute("""
            UPDATE guac_sessions
            SET state = 'active'
            WHERE id = $1
        """, sid)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'TERMINAL_SESSION_HANDOFF', 'guac_session', $2, '{}')
        """, user_id, sid)
    
    # Redirect with security headers
    response = RedirectResponse(url=client_url, status_code=302)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    
    return response


@app.post("/api/terminal/session/{session_id}/end")
async def end_terminal_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """End a terminal session"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        session = await conn.fetchrow("""
            SELECT id, user_id, state
            FROM guac_sessions
            WHERE id = $1
        """, session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Not your session")
        
        await conn.execute("""
            UPDATE guac_sessions
            SET state = 'ended', ended_at = NOW()
            WHERE id = $1
        """, session_id)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'TERMINAL_SESSION_END', 'guac_session', $2, '{}')
        """, user_id, session_id)
    
    return {"success": True, "message": "Session ended"}


@app.get("/api/terminal/session/{session_id}", response_model=SessionStatusResponse)
async def get_session_status(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get terminal session status"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        session = await conn.fetchrow("""
            SELECT id, user_id, state, created_at, expires_at
            FROM guac_sessions
            WHERE id = $1
        """, session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session['user_id'] != user_id:
            raise HTTPException(status_code=403, detail="Not your session")
        
        return SessionStatusResponse(
            session_id=session_id,
            state=session['state'],
            created_at=session['created_at'],
            expires_at=session['expires_at']
        )


@app.get("/api/terminal/sessions")
async def list_my_sessions(
    current_user: dict = Depends(get_current_user)
):
    """List user's terminal sessions"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        sessions = await conn.fetch("""
            SELECT id, state, created_at, expires_at, ended_at
            FROM guac_sessions
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT 20
        """, user_id)
        
        return [dict(s) for s in sessions]


# Health check
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "terminal"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)

