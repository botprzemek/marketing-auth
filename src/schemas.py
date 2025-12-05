from typing import List, Optional
from pydantic import BaseModel


class MessageOut(BaseModel):
    message: str


class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None


class RoleIn(BaseModel):
    name: str
    description: Optional[str] = None


class RoleUpdate(BaseModel):
    description: Optional[str] = None


class RoleOut(RoleBase):
    id: int
    permissions: Optional[List[str]] = None


class PermissionBase(BaseModel):
    name: str
    description: Optional[str] = None


class PermissionIn(BaseModel):
    name: str
    description: Optional[str] = None


class PermissionUpdate(BaseModel):
    description: Optional[str] = None


class PermissionOut(PermissionBase):
    id: int


class AssignIdsIn(BaseModel):
    permission_ids: Optional[List[int]] = None
    role_ids: Optional[List[int]] = None


class RolePermissionsOut(BaseModel):
    role_id: int
    assigned_permissions: List[int]


class RolePermissionsListOut(BaseModel):
    role_id: int
    permissions: List[PermissionOut]


class UserRolesOut(BaseModel):
    user_id: int
    assigned_roles: List[int]


class UserRolesListOut(BaseModel):
    user_id: int
    roles: List[RoleOut]


class UserPermissionsOut(BaseModel):
    user_id: int
    permissions: List[str]


class AccessCheckIn(BaseModel):
    user_id: int
    permission: str


class AccessCheckOut(BaseModel):
    allowed: bool
