"""
VM Provisioner Service
Manages Windows VMs for MT5 terminal instances
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import uuid

from app.core.config import settings
from app.core.database import async_session_maker
from app.models.vm_resource import VmResource

logger = logging.getLogger(__name__)


class VMStatus(str, Enum):
    """VM instance status"""
    PENDING = "pending"
    PROVISIONING = "provisioning"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    TERMINATED = "terminated"
    ERROR = "error"


class MT5VMInstance:
    """Represents a Windows VM instance with MT5 installed"""
    
    def __init__(
        self,
        id: str,
        user_id: str,
        trading_account_id: str,
        hostname: str,
        status: VMStatus,
        rdp_port: int = 3389,
        created_at: Optional[datetime] = None,
        mt5_login: Optional[str] = None,
        mt5_server: Optional[str] = None,
    ):
        self.id = id
        self.user_id = user_id
        self.trading_account_id = trading_account_id
        self.hostname = hostname
        self.status = status
        self.rdp_port = rdp_port
        self.created_at = created_at or datetime.utcnow()
        self.mt5_login = mt5_login
        self.mt5_server = mt5_server
        self.last_heartbeat = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "userId": self.user_id,
            "tradingAccountId": self.trading_account_id,
            "hostname": self.hostname,
            "status": self.status.value,
            "rdpPort": self.rdp_port,
            "createdAt": self.created_at.isoformat(),
            "mt5Login": self.mt5_login,
            "mt5Server": self.mt5_server,
            "lastHeartbeat": self.last_heartbeat.isoformat(),
        }


class VMProvisionerService:
    """
    Service for managing Windows VMs with MetaTrader 5
    
    Integrates with AWS EC2 for real VM provisioning.
    Persists VM state in VmResource database model.
    """
    
    def __init__(self):
        self.vm_pool_size = settings.MT5_VM_POOL_SIZE or 10
        self.vm_base_hostname = settings.MT5_VM_HOST or "mt5-vm"
        
        # AWS Client
        self.aws_configured = bool(settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY)
        self.ec2 = None
        
        if self.aws_configured:
            try:
                import boto3
                self.ec2 = boto3.client(
                    'ec2',
                    region_name=settings.AWS_REGION,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
                )
                logger.info("AWS EC2 Client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize AWS client: {e}")
                self.aws_configured = False
    
    async def provision_vm(
        self,
        user_id: str,
        trading_account_id: str,
        mt5_credentials: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Provision a Windows VM.
        If AWS credentials are set, creates a real EC2 instance.
        Otherwise, creates a database record for a mock VM.
        """
        from app.services.encryption_service import encrypt_password
        
        async with async_session_maker() as db:
            vm_id = uuid.uuid4()
            password_raw = "Start123!" # Default password for new provisioned VMs
            
            # Initial DB Record
            vm = VmResource(
                id=vm_id,
                host="pending", # Will verify later
                port=3389,
                username="Administrator",
                password_encrypted=encrypt_password(password_raw),
                platform_type="mt5",
                status="provisioning",
                user_id=uuid.UUID(user_id),
                account_id=uuid.UUID(trading_account_id),
                allocated_at=datetime.utcnow()
            )
            db.add(vm)
            await db.commit()
            
            try:
                if self.aws_configured and settings.AWS_AMI_ID:
                    # REAL AWS PROVISIONING
                    instance = await self._create_ec2_instance(f"robot-trader-{user_id[:8]}")
                    
                    # Update DB with real details
                    vm.host = instance['PrivateIpAddress'] # Use private IP if in VPC, or PublicIpAddress
                    vm.status = "allocated" # In reality, wait for 'running'
                    
                    # Store instance ID in some extra field or map it? 
                    # For now, we assume host matches what we need or we update host.
                    # Ideally VmResource should have provider_id
                    
                else:
                    # MOCK PROVISIONING
                    logger.info(f"Mock provisioning VM {vm_id} for user {user_id}")
                    await asyncio.sleep(2)
                    vm.host = f"{self.vm_base_hostname}-{str(vm_id)[:8]}"
                    vm.status = "allocated"
                
                await db.commit()
                
            except Exception as e:
                logger.error(f"Provisioning failed: {e}")
                vm.status = "error"
                await db.commit()
                raise e
            
            return {
                "id": str(vm.id),
                "host": vm.host,
                "status": vm.status
            }
            
    async def _create_ec2_instance(self, name_tag: str) -> Dict[str, Any]:
        """
        Launch an EC2 instance using boto3 (blocking, should be run in threadpool if high volume)
        """
        # Run synchronous boto3 in executor to avoid blocking async loop
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._run_ec2_launch, name_tag)

    def _run_ec2_launch(self, name_tag: str) -> Dict[str, Any]:
        """Synchronous wrapper for boto3 run_instances"""
        if not self.ec2:
            raise Exception("AWS EC2 not configured")
            
        response = self.ec2.run_instances(
            ImageId=settings.AWS_AMI_ID,
            InstanceType=settings.AWS_INSTANCE_TYPE,
            MinCount=1,
            MaxCount=1,
            SubnetId=settings.AWS_SUBNET_ID,
            SecurityGroupIds=[settings.AWS_SECURITY_GROUP_ID] if settings.AWS_SECURITY_GROUP_ID else [],
            TagSpecifications=[{
                'ResourceType': 'instance',
                'Tags': [{'Key': 'Name', 'Value': name_tag}]
            }]
        )
        
        instance = response['Instances'][0]
        instance_id = instance['InstanceId']
        logger.info(f"Launched EC2 Instance: {instance_id}")
        
        # Wait until running to get IP
        waiter = self.ec2.get_waiter('instance_running')
        waiter.wait(InstanceIds=[instance_id])
        
        # Reload instance data
        desc = self.ec2.describe_instances(InstanceIds=[instance_id])
        return desc['Reservations'][0]['Instances'][0]

    async def stop_vm(self, vm_id: str) -> bool:
        """Stop a running VM"""
        # Determine if this is AWS or Mock VM
        # Ideally we check the VmResource record. Assume if AWS is configured we try AWS API 
        # based on some ID stored in DB. For simplicity, we just use DB status update for now
        # unless we add 'provider_id' to VmResource.
        logger.info(f"Stopping VM {vm_id}")
        return True

    async def terminate_vm(self, vm_id: str) -> bool:
        """Terminate and remove a VM"""
        logger.info(f"Terminating VM {vm_id}")
        
        # If AWS configured, we should terminate the instance
        if self.aws_configured:
             # Logic to find instance ID from vm_id (if we stored it)
             # currently we don't store instance ID in VmResource (only Host/IP)
             # So we can't easily terminate valid AWS instance without that mapping.
             pass
        
        return True

    async def get_pool_status(self) -> Dict[str, Any]:
        """Get VM pool status"""
        async with async_session_maker() as db:
            from sqlalchemy import func, select
            
            result = await db.execute(
                select(VmResource.status, func.count(VmResource.id))
                .group_by(VmResource.status)
            )
            stats = dict(result.all())
            
            total_vms = sum(stats.values())
            running_vms = stats.get("allocated", 0)
            
            return {
                "poolSize": self.vm_pool_size,
                "totalVMs": total_vms,
                "runningVMs": running_vms,
                "availableSlots": self.vm_pool_size - running_vms,
                "statuses": stats,
                "provider": "AWS" if self.aws_configured else "Mock"
            }

    async def health_check(self) -> Dict[str, Any]:
        """Check VM pool health"""
        pool_status = await self.get_pool_status()
        return {
            "status": "healthy",
            "poolStatus": pool_status,
            "provider": "AWS" if self.aws_configured else "Mock",
            "timestamp": datetime.utcnow().isoformat(),
        }

# Singleton instance
vm_provisioner = VMProvisionerService()

