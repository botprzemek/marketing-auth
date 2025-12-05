from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, FastAPI, HTTPException

from .cache import InMemoryKV, UserPermsCache
from .db import SQLiteDB
from .repo import Repo
from .schemas import (
    AccessCheckIn,
    AccessCheckOut,
    AssignIdsIn,
    MessageOut,
    PermissionIn,
    PermissionOut,
    PermissionUpdate,
    RoleIn,
    RoleOut,
    RolePermissionsListOut,
    RolePermissionsOut,
    RoleUpdate,
    UserPermissionsOut,
    UserRolesListOut,
    UserRolesOut,
)


def get_repo(app: FastAPI = Depends()) -> Repo:
    repo: Repo = app.state.repo  # type: ignore[attr-defined]
    return repo


def get_cache(app: FastAPI = Depends()) -> UserPermsCache:
    cache: UserPermsCache = app.state.cache  # type: ignore[attr-defined]
    return cache


router = APIRouter()


@router.get("/roles", response_model=List[RoleOut])
def list_roles(repo: Repo = Depends(get_repo)):
    roles = repo.list_roles()
    out: List[RoleOut] = []
    for r in roles:
        perms = repo.list_permission_names_for_role(r["id"])
        out.append(RoleOut(id=r["id"], name=r["name"], description=r.get(
            "description"), permissions=perms))
    return out


@router.post("/roles", response_model=RoleOut)
def create_role(payload: RoleIn, repo: Repo = Depends(get_repo)):
    role = repo.create_role(payload.name, payload.description)
    return RoleOut(**role, permissions=[])


@router.put("/roles/{role_id}", response_model=RoleOut)
def update_role(role_id: int, payload: RoleUpdate, repo: Repo = Depends(get_repo)):
    updated = repo.update_role(role_id, payload.description)
    if not updated:
        raise HTTPException(status_code=404, detail="Role not found")
    perms = repo.list_permission_names_for_role(role_id)
    return RoleOut(**updated, permissions=perms)


@router.delete("/roles/{role_id}", response_model=MessageOut)
async def delete_role(role_id: int, repo: Repo = Depends(get_repo), cache: UserPermsCache = Depends(get_cache)):
    # Invalidate caches for all users who have this role
    user_ids = repo.get_user_ids_for_role(role_id)
    repo.delete_role(role_id)
    for uid in user_ids:
        await cache.invalidate(uid)
    return MessageOut(message="Role deleted successfully")


@router.get("/permissions", response_model=List[PermissionOut])
def list_permissions(repo: Repo = Depends(get_repo)):
    return [PermissionOut(**p) for p in repo.list_permissions()]


@router.post("/permissions", response_model=PermissionOut)
def create_permission(payload: PermissionIn, repo: Repo = Depends(get_repo)):
    perm = repo.create_permission(payload.name, payload.description)
    return PermissionOut(**perm)


@router.put("/permissions/{permission_id}", response_model=PermissionOut)
def update_permission(permission_id: int, payload: PermissionUpdate, repo: Repo = Depends(get_repo)):
    updated = repo.update_permission(permission_id, payload.description)
    if not updated:
        raise HTTPException(status_code=404, detail="Permission not found")
    return PermissionOut(**updated)


@router.delete("/permissions/{permission_id}", response_model=MessageOut)
async def delete_permission(permission_id: int, repo: Repo = Depends(get_repo), cache: UserPermsCache = Depends(get_cache)):
    # Find roles with this permission and invalidate users for those roles
    role_ids = repo.get_role_ids_for_permission(permission_id)
    # Delete the permission
    repo.delete_permission(permission_id)
    # Invalidate affected users
    seen = set()
    for rid in role_ids:
        for uid in repo.get_user_ids_for_role(rid):
            if uid not in seen:
                seen.add(uid)
                await cache.invalidate(uid)
    return MessageOut(message="Permission deleted successfully")


@router.post("/roles/{role_id}/permissions", response_model=RolePermissionsOut)
async def assign_permissions_to_role(role_id: int, payload: AssignIdsIn, repo: Repo = Depends(get_repo), cache: UserPermsCache = Depends(get_cache)):
    ids = payload.permission_ids or []
    try:
        assigned = repo.assign_permissions_to_role(role_id, ids)
    except ValueError:
        raise HTTPException(status_code=404, detail="Role not found")
    # Invalidate all users who have this role
    user_ids = repo.get_user_ids_for_role(role_id)
    for uid in user_ids:
        await cache.invalidate(uid)
    return RolePermissionsOut(role_id=role_id, assigned_permissions=assigned)


@router.get("/roles/{role_id}/permissions", response_model=RolePermissionsListOut)
def list_role_permissions(role_id: int, repo: Repo = Depends(get_repo)):
    perms = [PermissionOut(**p)
             for p in repo.list_permissions_for_role(role_id)]
    return RolePermissionsListOut(role_id=role_id, permissions=perms)


@router.post("/users/{user_id}/roles", response_model=UserRolesOut)
async def assign_roles_to_user(user_id: int, payload: AssignIdsIn, repo: Repo = Depends(get_repo), cache: UserPermsCache = Depends(get_cache)):
    ids = payload.role_ids or []
    assigned = repo.assign_roles_to_user(user_id, ids)
    await cache.invalidate(user_id)
    return UserRolesOut(user_id=user_id, assigned_roles=assigned)


@router.get("/users/{user_id}/roles", response_model=UserRolesListOut)
def list_user_roles(user_id: int, repo: Repo = Depends(get_repo)):
    roles = [RoleOut(id=r["id"], name=r["name"], description=r.get(
        "description")) for r in repo.list_roles_for_user(user_id)]
    return UserRolesListOut(user_id=user_id, roles=roles)


@router.get("/users/{user_id}/permissions", response_model=UserPermissionsOut)
async def list_user_permissions(user_id: int, repo: Repo = Depends(get_repo), cache: UserPermsCache = Depends(get_cache)):
    cached = await cache.get_permissions(user_id)
    if cached is not None:
        return UserPermissionsOut(user_id=user_id, permissions=cached)
    perms = repo.list_permission_names_for_user(user_id)
    await cache.set_permissions(user_id, perms)
    return UserPermissionsOut(user_id=user_id, permissions=perms)


@router.post("/access/check", response_model=AccessCheckOut)
async def access_check(payload: AccessCheckIn, repo: Repo = Depends(get_repo), cache: UserPermsCache = Depends(get_cache)):
    cached = await cache.get_permissions(payload.user_id)
    if cached is None:
        cached = repo.list_permission_names_for_user(payload.user_id)
        await cache.set_permissions(payload.user_id, cached)
    return AccessCheckOut(allowed=payload.permission in cached)


def attach_routes(app: FastAPI):
    app.include_router(router)
