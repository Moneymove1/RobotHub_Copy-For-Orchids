"""
Robot Files API Endpoints (Admin Only)
CRUD for robot source files, versions, and parameter scanning
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import json

from app.core.database import get_async_session
from app.core.deps import get_current_admin
from app.models.robot_definition import RobotDefinition
from app.models.robot_source_file import RobotSourceFile
from app.models.robot_version import RobotVersion
from app.models.user import User
import uuid

router = APIRouter(prefix="/admin/robots", tags=["admin-robots"])


# ============= SCHEMAS =============

class FileCreateRequest(BaseModel):
    filename: str
    file_type: str  # 'python', 'mql5', 'json', 'binary'
    content: Optional[str] = None
    is_entry_point: bool = False


class FileUpdateRequest(BaseModel):
    content: str


class VersionCreateRequest(BaseModel):
    version_tag: Optional[str] = None
    changelog: Optional[str] = None


# ============= FILES ENDPOINTS =============

@router.get("/{robot_id}/files")
async def list_robot_files(
    robot_id: str,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """List all source files for a robot definition"""
    # Check robot exists
    robot_result = await db.execute(
        select(RobotDefinition).where(RobotDefinition.id == robot_id)
    )
    robot = robot_result.scalar_one_or_none()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")
    
    # Get files
    files_result = await db.execute(
        select(RobotSourceFile).where(RobotSourceFile.robot_definition_id == robot_id)
    )
    files = files_result.scalars().all()
    
    return {
        "robot_id": robot_id,
        "name": robot.name,
        "files": [
            {
                "id": f.id,
                "filename": f.filename,
                "file_type": f.file_type,
                "is_entry_point": f.is_entry_point,
                "updated_at": f.updated_at.isoformat() if f.updated_at else None
            }
            for f in files
        ]
    }


@router.get("/{robot_id}/files/{file_id}")
async def get_file_content(
    robot_id: str,
    file_id: str,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Get full content of a specific file"""
    result = await db.execute(
        select(RobotSourceFile).where(
            RobotSourceFile.id == file_id,
            RobotSourceFile.robot_definition_id == robot_id
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return file.to_dict()


@router.post("/{robot_id}/files")
async def create_file(
    robot_id: str,
    request: FileCreateRequest,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Create a new source file"""
    # Check robot exists
    robot_result = await db.execute(
        select(RobotDefinition).where(RobotDefinition.id == robot_id)
    )
    if not robot_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Robot not found")
    
    # Create file
    new_file = RobotSourceFile(
        id=str(uuid.uuid4()),
        robot_definition_id=robot_id,
        filename=request.filename,
        file_type=request.file_type,
        content=request.content,
        is_entry_point=request.is_entry_point
    )
    
    db.add(new_file)
    await db.commit()
    await db.refresh(new_file)
    
    return new_file.to_dict()


@router.put("/{robot_id}/files/{file_id}")
async def update_file(
    robot_id: str,
    file_id: str,
    request: FileUpdateRequest,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Update file content (auto-save)"""
    result = await db.execute(
        select(RobotSourceFile).where(
            RobotSourceFile.id == file_id,
            RobotSourceFile.robot_definition_id == robot_id
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    file.content = request.content
    file.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return {"ok": True, "updated_at": file.updated_at.isoformat()}


@router.delete("/{robot_id}/files/{file_id}")
async def delete_file(
    robot_id: str,
    file_id: str,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Delete a source file"""
    result = await db.execute(
        select(RobotSourceFile).where(
            RobotSourceFile.id == file_id,
            RobotSourceFile.robot_definition_id == robot_id
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    await db.delete(file)
    await db.commit()
    
    return {"ok": True}


# ============= VERSIONS ENDPOINTS =============

@router.get("/{robot_id}/versions")
async def list_versions(
    robot_id: str,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """List all versions of a robot"""
    result = await db.execute(
        select(RobotVersion)
        .where(RobotVersion.robot_definition_id == robot_id)
        .order_by(RobotVersion.version_number.desc())
    )
    versions = result.scalars().all()
    
    return {
        "versions": [
            {
                "id": v.id,
                "version_number": v.version_number,
                "version_tag": v.version_tag,
                "changelog": v.changelog,
                "created_at": v.created_at.isoformat() if v.created_at else None
            }
            for v in versions
        ]
    }


@router.post("/{robot_id}/versions")
async def create_version(
    robot_id: str,
    request: VersionCreateRequest,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Create a new version snapshot"""
    # Get current files
    files_result = await db.execute(
        select(RobotSourceFile).where(RobotSourceFile.robot_definition_id == robot_id)
    )
    files = files_result.scalars().all()
    
    if not files:
        raise HTTPException(status_code=400, detail="No files to snapshot")
    
    # Get next version number
    max_version_result = await db.execute(
        select(func.max(RobotVersion.version_number))
        .where(RobotVersion.robot_definition_id == robot_id)
    )
    max_version = max_version_result.scalar() or 0
    
    # Create snapshot
    snapshot = {
        "files": [f.to_dict() for f in files]
    }
    
    new_version = RobotVersion(
        id=str(uuid.uuid4()),
        robot_definition_id=robot_id,
        version_number=max_version + 1,
        version_tag=request.version_tag,
        snapshot=snapshot,
        changelog=request.changelog,
        created_by=str(admin.id)
    )
    
    db.add(new_version)
    await db.commit()
    await db.refresh(new_version)
    
    return {
        "version_id": new_version.id,
        "version_number": new_version.version_number,
        "version_tag": new_version.version_tag,
        "created_at": new_version.created_at.isoformat()
    }


@router.post("/{robot_id}/versions/{version_id}/restore")
async def restore_version(
    robot_id: str,
    version_id: str,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Restore robot files to a specific version"""
    # Get version
    version_result = await db.execute(
        select(RobotVersion).where(
            RobotVersion.id == version_id,
            RobotVersion.robot_definition_id == robot_id
        )
    )
    version = version_result.scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    # Delete current files
    current_files_result = await db.execute(
        select(RobotSourceFile).where(RobotSourceFile.robot_definition_id == robot_id)
    )
    for f in current_files_result.scalars().all():
        await db.delete(f)
    
    # Restore from snapshot
    for file_data in version.snapshot.get("files", []):
        restored_file = RobotSourceFile(
            id=str(uuid.uuid4()),
            robot_definition_id=robot_id,
            filename=file_data["filename"],
            file_type=file_data["file_type"],
            content=file_data.get("content"),
            binary_url=file_data.get("binary_url"),
            is_entry_point=file_data.get("is_entry_point", False)
        )
        db.add(restored_file)
    
    await db.commit()
    
    return {"ok": True, "restored_version": version.version_number}


# ============= PARAMETER SCANNING =============

@router.post("/{robot_id}/scan-parameters")
async def scan_parameters(
    robot_id: str,
    db: AsyncSession = Depends(get_async_session),
    admin: User = Depends(get_current_admin)
):
    """Scan source code for configurable parameters"""
    # Get entry point file
    result = await db.execute(
        select(RobotSourceFile).where(
            RobotSourceFile.robot_definition_id == robot_id,
            RobotSourceFile.is_entry_point == True
        )
    )
    entry_file = result.scalar_one_or_none()
    
    if not entry_file or not entry_file.content:
        # Fall back to first file
        result = await db.execute(
            select(RobotSourceFile).where(
                RobotSourceFile.robot_definition_id == robot_id
            ).limit(1)
        )
        entry_file = result.scalar_one_or_none()
    
    if not entry_file or not entry_file.content:
        return {"detected_parameters": [], "message": "No source code found"}
    
    detected = []
    
    # Python parameter detection
    if entry_file.file_type == 'python':
        import re
        # Look for class __init__ arguments with defaults
        init_pattern = r"def __init__\s*\([^)]*self[^)]*,\s*([^)]+)\)"
        match = re.search(init_pattern, entry_file.content)
        if match:
            args = match.group(1)
            # Parse each argument
            arg_pattern = r"(\w+)\s*[=:]\s*([^,\)]+)"
            for m in re.finditer(arg_pattern, args):
                name = m.group(1)
                default = m.group(2).strip()
                param_type = "string"
                if default.replace('.','').isdigit():
                    param_type = "float" if '.' in default else "int"
                elif default.lower() in ('true', 'false'):
                    param_type = "bool"
                detected.append({
                    "name": name,
                    "type": param_type,
                    "default": default,
                    "file": entry_file.filename
                })
        
        # Look for PARAM_ constants
        const_pattern = r"PARAM_(\w+)\s*=\s*([^\n]+)"
        for m in re.finditer(const_pattern, entry_file.content):
            detected.append({
                "name": m.group(1).lower(),
                "type": "string",
                "default": m.group(2).strip(),
                "file": entry_file.filename
            })
    
    # MQL5 parameter detection
    elif entry_file.file_type in ('mql5', 'mq5'):
        import re
        # Look for 'input' declarations
        input_pattern = r"input\s+(\w+)\s+(\w+)\s*=\s*([^;]+);"
        for m in re.finditer(input_pattern, entry_file.content):
            detected.append({
                "name": m.group(2),
                "type": m.group(1).lower(),
                "default": m.group(3).strip(),
                "file": entry_file.filename
            })
    
    return {
        "detected_parameters": detected,
        "file_scanned": entry_file.filename
    }
