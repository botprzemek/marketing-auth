from __future__ import annotations

from typing import Dict, List, Optional

from .db import SQLiteDB


class Repo:
    def __init__(self, db: SQLiteDB):
        self.db = db

    # Roles CRUD
    def list_roles(self) -> List[dict]:
        return self.db.all("SELECT id, name, description FROM roles ORDER BY id")

    def get_role(self, role_id: int) -> Optional[dict]:
        return self.db.one("SELECT id, name, description FROM roles WHERE id = ?", (role_id,))

    def create_role(self, name: str, description: Optional[str]) -> dict:
        role_id = self.db.insert(
            "INSERT INTO roles (name, description) VALUES (?, ?)", (name,
                                                                    description)
        )
        return {"id": role_id, "name": name, "description": description}

    def update_role(self, role_id: int, description: Optional[str]) -> Optional[dict]:
        existing = self.get_role(role_id)
        if not existing:
            return None
        self.db.execute(
            "UPDATE roles SET description = ? WHERE id = ?", (description, role_id))
        self.db.commit()
        existing["description"] = description
        return existing

    def delete_role(self, role_id: int) -> bool:
        self.db.execute("DELETE FROM roles WHERE id = ?", (role_id,))
        self.db.commit()
        return True

    # Permissions CRUD
    def list_permissions(self) -> List[dict]:
        return self.db.all("SELECT id, name, description FROM permissions ORDER BY id")

    def get_permission(self, permission_id: int) -> Optional[dict]:
        return self.db.one(
            "SELECT id, name, description FROM permissions WHERE id = ?", (
                permission_id,)
        )

    def create_permission(self, name: str, description: Optional[str]) -> dict:
        perm_id = self.db.insert(
            "INSERT INTO permissions (name, description) VALUES (?, ?)", (
                name, description)
        )
        return {"id": perm_id, "name": name, "description": description}

    def update_permission(self, permission_id: int, description: Optional[str]) -> Optional[dict]:
        existing = self.get_permission(permission_id)
        if not existing:
            return None
        self.db.execute(
            "UPDATE permissions SET description = ? WHERE id = ?",
            (description, permission_id),
        )
        self.db.commit()
        existing["description"] = description
        return existing

    def delete_permission(self, permission_id: int) -> bool:
        self.db.execute("DELETE FROM permissions WHERE id = ?",
                        (permission_id,))
        self.db.commit()
        return True

    # Role-Permissions relations
    def assign_permissions_to_role(self, role_id: int, permission_ids: List[int]) -> List[int]:
        # ensure role exists
        if not self.get_role(role_id):
            raise ValueError("Role not found")
        # insert ignore duplicates
        for pid in permission_ids:
            self.db.execute(
                "INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?)",
                (role_id, pid),
            )
        self.db.commit()
        return permission_ids

    def list_permissions_for_role(self, role_id: int) -> List[dict]:
        sql = (
            "SELECT p.id, p.name, p.description FROM permissions p "
            "JOIN role_permissions rp ON rp.permission_id = p.id "
            "WHERE rp.role_id = ? ORDER BY p.id"
        )
        return self.db.all(sql, (role_id,))

    # User-Roles relations
    def assign_roles_to_user(self, user_id: int, role_ids: List[int]) -> List[int]:
        # upsert user if not exists (users table requires unique username normally; we will ensure row existence by id)
        # If user does not exist, create a placeholder user
        user = self.db.one("SELECT id FROM users WHERE id = ?", (user_id,))
        if not user:
            # create placeholder username
            self.db.insert(
                "INSERT INTO users (id, username, is_active) VALUES (?, ?, 1)",
                (user_id, f"user_{user_id}"),
            )
        for rid in role_ids:
            self.db.execute(
                "INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)",
                (user_id, rid),
            )
        self.db.commit()
        return role_ids

    def list_roles_for_user(self, user_id: int) -> List[dict]:
        sql = (
            "SELECT r.id, r.name, r.description FROM roles r "
            "JOIN user_roles ur ON ur.role_id = r.id "
            "WHERE ur.user_id = ? ORDER BY r.id"
        )
        return self.db.all(sql, (user_id,))

    # Aggregation
    def list_permission_names_for_user(self, user_id: int) -> List[str]:
        sql = (
            "SELECT DISTINCT p.name FROM permissions p "
            "JOIN role_permissions rp ON rp.permission_id = p.id "
            "JOIN user_roles ur ON ur.role_id = rp.role_id "
            "WHERE ur.user_id = ? ORDER BY p.name"
        )
        rows = self.db.all(sql, (user_id,))
        return [r["name"] for r in rows]

    def list_permission_names_for_role(self, role_id: int) -> List[str]:
        sql = (
            "SELECT p.name FROM permissions p "
            "JOIN role_permissions rp ON rp.permission_id = p.id "
            "WHERE rp.role_id = ? ORDER BY p.name"
        )
        rows = self.db.all(sql, (role_id,))
        return [r["name"] for r in rows]

    # Helpers for cache invalidation
    def get_user_ids_for_role(self, role_id: int) -> List[int]:
        rows = self.db.all(
            "SELECT DISTINCT user_id FROM user_roles WHERE role_id = ?", (role_id,))
        return [int(r["user_id"]) for r in rows]

    def get_role_ids_for_permission(self, permission_id: int) -> List[int]:
        rows = self.db.all(
            "SELECT DISTINCT role_id FROM role_permissions WHERE permission_id = ?",
            (permission_id,),
        )
        return [int(r["role_id"]) for r in rows]
