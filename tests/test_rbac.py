import os
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from src.app import create_app
from src.db import SQLiteDB


def load_migration_sql() -> str:
    here = Path(__file__).resolve().parent.parent
    sql_path = here / "migrations" / "0001_seed.sql"
    with open(sql_path, "r", encoding="utf-8") as f:
        return f.read()


def setup_app_with_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(load_migration_sql())
    app = create_app(conn)
    return app


def test_rbac_flow():
    app = setup_app_with_db()
    client = TestClient(app)

    # Create roles
    r1 = client.post(
        "/roles", json={"name": "admin", "description": "System administrator"})
    assert r1.status_code == 200
    role_admin = r1.json()

    r2 = client.post(
        "/roles", json={"name": "editor", "description": "Can edit and publish content"})
    assert r2.status_code == 200
    role_editor = r2.json()

    # Create permissions
    p1 = client.post(
        "/permissions", json={"name": "user:create", "description": "Create a new user"})
    p2 = client.post(
        "/permissions", json={"name": "user:delete", "description": "Delete a user"})
    p3 = client.post(
        "/permissions", json={"name": "article:publish", "description": "Publish an article"})
    assert p1.status_code == p2.status_code == p3.status_code == 200
    perm_create = p1.json()
    perm_delete = p2.json()
    perm_publish = p3.json()

    # Assign permissions to roles
    a1 = client.post(f"/roles/{role_admin['id']}/permissions", json={
                     "permission_ids": [perm_create['id'], perm_delete['id']]})
    a2 = client.post(
        f"/roles/{role_editor['id']}/permissions", json={"permission_ids": [perm_publish['id']]})
    assert a1.status_code == a2.status_code == 200

    # Verify roles list with permissions
    roles_resp = client.get("/roles")
    assert roles_resp.status_code == 200
    roles = roles_resp.json()
    assert any(r["name"] == "admin" and set(r["permissions"])
               == {"user:create", "user:delete"} for r in roles)
    assert any(r["name"] == "editor" and set(r["permissions"])
               == {"article:publish"} for r in roles)

    # Assign roles to user 10
    ur = client.post(f"/users/10/roles",
                     json={"role_ids": [role_admin['id'], role_editor['id']]})
    assert ur.status_code == 200

    # Get user roles
    uroles = client.get("/users/10/roles").json()["roles"]
    assert {r["name"] for r in uroles} == {"admin", "editor"}

    # Get user permissions (should be cached thereafter)
    up = client.get("/users/10/permissions")
    assert up.status_code == 200
    perms = set(up.json()["permissions"])
    assert perms == {"user:create", "user:delete", "article:publish"}

    # Access check
    ac = client.post(
        "/access/check", json={"user_id": 10, "permission": "article:publish"})
    assert ac.status_code == 200
    assert ac.json()["allowed"] is True

    ac2 = client.post(
        "/access/check", json={"user_id": 10, "permission": "lists:read"})
    assert ac2.status_code == 200
    assert ac2.json()["allowed"] is False

    # Update role description
    upd = client.put(
        f"/roles/{role_editor['id']}", json={"description": "Editor with limited access"})
    assert upd.status_code == 200
    assert upd.json()["description"] == "Editor with limited access"

    # Update permission description
    upd_p = client.put(f"/permissions/{perm_publish['id']}", json={
                       "description": "Publish articles to public feed"})
    assert upd_p.status_code == 200
    assert upd_p.json()["description"] == "Publish articles to public feed"

    # Delete permission and role should still be deletable
    del_p = client.delete(f"/permissions/{perm_delete['id']}")
    assert del_p.status_code == 200
    assert del_p.json()["message"] == "Permission deleted successfully"

    del_r = client.delete(f"/roles/{role_editor['id']}")
    assert del_r.status_code == 200
    assert del_r.json()["message"] == "Role deleted successfully"
