# -*- coding: utf-8 -*-
from app.core.security import hash_password
from app.data.default_questions import QUESTIONS
from app.data.validation_datasets import VALIDATION_DATASETS
from app.db import Base, SessionLocal, engine
from app.models import Dataset, JudgeCriteria, Permission, Role, User
from app.services.eval_runner import DEFAULT_DIMENSIONS, DEFAULT_TEMPLATE

PERMISSIONS = [
    ("model:create", "创建模型", "model"),
    ("model:read", "查看模型", "model"),
    ("model:update", "修改模型", "model"),
    ("model:delete", "删除模型", "model"),
    ("mcp:read", "查看 MCP", "mcp"),
    ("mcp:control", "控制 MCP", "mcp"),
    ("eval:run", "执行评测", "eval"),
    ("eval:read", "查看评测", "eval"),
    ("dataset:create", "创建数据集", "dataset"),
    ("dataset:read", "查看数据集", "dataset"),
    ("dataset:update", "修改数据集", "dataset"),
    ("dataset:delete", "删除数据集", "dataset"),
    ("evaluation:create", "创建评测", "evaluation"),
    ("evaluation:read", "查看评测", "evaluation"),
    ("evaluation:run", "执行评测", "evaluation"),
    ("evaluation:delete", "删除评测", "evaluation"),
    ("criteria:create", "创建评测标准", "criteria"),
    ("criteria:read", "查看评测标准", "criteria"),
    ("criteria:update", "修改评测标准", "criteria"),
    ("criteria:delete", "删除评测标准", "criteria"),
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

EVALUATOR_CODES = [
    "model:read", "mcp:read", "mcp:control", "eval:run", "eval:read",
    "dataset:read", "evaluation:create", "evaluation:read", "evaluation:run",
    "criteria:read",
    "user:read", "role:read", "apikey:read", "log:read",
]

VIEWER_CODES = [
    "model:read", "user:read", "role:read", "apikey:read", "log:read",
    "dataset:read", "evaluation:read", "criteria:read",
]

DEFAULT_DATASET_NAME = "默认评测集（8维度24题）"
DEFAULT_CRITERIA_NAME = "默认评测标准（4维度）"


def _ensure_permissions(db) -> dict[str, Permission]:
    perm_map: dict[str, Permission] = {}
    for code, name, module in PERMISSIONS:
        p = db.query(Permission).filter(Permission.code == code).first()
        if not p:
            p = Permission(code=code, name=name, module=module)
            db.add(p)
        perm_map[code] = p
    db.flush()
    return perm_map


def _ensure_roles(db, perm_map: dict[str, Permission]) -> None:
    admin = db.query(Role).filter(Role.code == "admin").first()
    if not admin:
        admin = Role(name="管理员", code="admin", description=ROLES["admin"])
        db.add(admin)
    admin.permissions = list(perm_map.values())

    evaluator = db.query(Role).filter(Role.code == "evaluator").first()
    if not evaluator:
        evaluator = Role(name="评测员", code="evaluator", description=ROLES["evaluator"])
        db.add(evaluator)
    evaluator.permissions = [perm_map[c] for c in EVALUATOR_CODES]

    viewer = db.query(Role).filter(Role.code == "viewer").first()
    if not viewer:
        viewer = Role(name="只读", code="viewer", description=ROLES["viewer"])
        db.add(viewer)
    viewer.permissions = [perm_map[c] for c in VIEWER_CODES]
    db.flush()


def _ensure_admin(db) -> None:
    admin_user = db.query(User).filter(User.username == "admin").first()
    if admin_user:
        return
    admin = db.query(Role).filter(Role.code == "admin").first()
    admin_user = User(
        username="admin",
        password_hash=hash_password("admin123"),
        email="admin@aurbench.local",
    )
    admin_user.roles = [admin]
    db.add(admin_user)
    db.flush()


def _ensure_default_dataset(db) -> None:
    if db.query(Dataset).filter(Dataset.name == DEFAULT_DATASET_NAME).first():
        return
    ds = Dataset(
        name=DEFAULT_DATASET_NAME,
        description="内置默认评测题集，覆盖 8 个评测维度共 24 题。",
        questions=QUESTIONS,
    )
    db.add(ds)
    db.flush()


def _ensure_default_criteria(db) -> None:
    if db.query(JudgeCriteria).filter(JudgeCriteria.name == DEFAULT_CRITERIA_NAME).first():
        return
    c = JudgeCriteria(
        name=DEFAULT_CRITERIA_NAME,
        description="内置默认裁判评分标准：正确性 / 完整性 / 流畅性 / 格式遵循，加权合成裁判分。",
        dimensions=DEFAULT_DIMENSIONS,
        template=DEFAULT_TEMPLATE,
        is_default=True,
    )
    db.add(c)
    db.flush()


def _auto_migrate(db) -> None:
    """轻量迁移：为已存在的表补齐缺失列（替代手动 ALTER TABLE）。"""
    from sqlalchemy import inspect, text

    inspector = inspect(db.bind)
    existing_tables = set(inspector.get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name not in existing_tables:
            continue
        existing_cols = {c["name"] for c in inspector.get_columns(table.name)}
        for col in table.columns:
            if col.name in existing_cols:
                continue
            col_type = col.type.compile(dialect=db.bind.dialect)
            default_sql = ""
            if col.default is not None and not getattr(col.default, "is_callable", False):
                arg = getattr(col.default, "arg", None)
                if isinstance(arg, str):
                    default_sql = f" DEFAULT '{arg}'"
                elif isinstance(arg, bool):
                    default_sql = f" DEFAULT {int(arg)}"
                elif isinstance(arg, (int, float)):
                    default_sql = f" DEFAULT {arg}"
            db.execute(text(f"ALTER TABLE {table.name} ADD COLUMN {col.name} {col_type}{default_sql}"))
    db.commit()


def _ensure_validation_datasets(db) -> None:
    for vd in VALIDATION_DATASETS:
        if db.query(Dataset).filter(Dataset.name == vd["name"]).first():
            continue
        ds = Dataset(
            name=vd["name"],
            description=vd["description"],
            type=vd["type"],
            tasks=vd["tasks"],
        )
        db.add(ds)
    db.flush()


def init():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _auto_migrate(db)
        perm_map = _ensure_permissions(db)
        _ensure_roles(db, perm_map)
        _ensure_admin(db)
        _ensure_default_dataset(db)
        _ensure_default_criteria(db)
        _ensure_validation_datasets(db)
        db.commit()
        print("初始化完成：admin / admin123")
    finally:
        db.close()


if __name__ == "__main__":
    init()
