# -*- coding: utf-8 -*-
from app.core.security import hash_password
from app.db import Base, SessionLocal, engine
from app.models import Permission, Role, User

PERMISSIONS = [
    ("model:create", "创建模型", "model"),
    ("model:read", "查看模型", "model"),
    ("model:update", "修改模型", "model"),
    ("model:delete", "删除模型", "model"),
    ("mcp:read", "查看 MCP", "mcp"),
    ("mcp:control", "控制 MCP", "mcp"),
    ("eval:run", "执行评测", "eval"),
    ("eval:read", "查看评测", "eval"),
    ("user:create", "创建用户", "user"),
    ("user:read", "查看用户", "user"),
    ("user:update", "修改用户", "user"),
    ("user:delete", "删除用户", "user"),
    ("role:create", "创建角色", "role"),
    ("role:read", "查看角色", "role"),
    ("role:update", "修改角色", "role"),
    ("role:delete", "删除角色", "role"),
    ("apikey:create", "创建 Key", "access"),
    ("apikey:read", "查看 Key", "access"),
    ("apikey:delete", "撤销 Key", "access"),
    ("log:read", "查看日志", "log"),
]

ROLES = {
    "admin": "全部权限",
    "evaluator": "模型/评测/MCP/日志查看，评测执行",
    "viewer": "只读",
}


def init():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).first():
            return

        perm_map: dict[str, Permission] = {}
        for code, name, module in PERMISSIONS:
            p = Permission(code=code, name=name, module=module)
            db.add(p)
            perm_map[code] = p
        db.flush()

        admin = Role(name="管理员", code="admin", description=ROLES["admin"])
        admin.permissions = list(perm_map.values())
        db.add(admin)

        evaluator_codes = [
            "model:read", "mcp:read", "mcp:control", "eval:run", "eval:read",
            "user:read", "role:read", "apikey:read", "log:read",
        ]
        evaluator = Role(name="评测员", code="evaluator", description=ROLES["evaluator"])
        evaluator.permissions = [perm_map[c] for c in evaluator_codes]
        db.add(evaluator)

        viewer_codes = ["model:read", "user:read", "role:read", "apikey:read", "log:read"]
        viewer = Role(name="只读", code="viewer", description=ROLES["viewer"])
        viewer.permissions = [perm_map[c] for c in viewer_codes]
        db.add(viewer)

        admin_user = User(
            username="admin",
            password_hash=hash_password("admin123"),
            email="admin@aurbench.local",
        )
        admin_user.roles = [admin]
        db.add(admin_user)

        db.commit()
        print("初始化完成：admin / admin123")
    finally:
        db.close()


if __name__ == "__main__":
    init()
