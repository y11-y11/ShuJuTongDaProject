"""SQL 只读安全校验（对应 BR-SQL-001 / BR-SQL-002 / ADR-008）。"""
import sqlparse
from sqlparse import tokens as T

READ_ONLY_KEYWORDS = {"SELECT", "WITH", "EXPLAIN", "DESC", "DESCRIBE", "SHOW"}
FORBIDDEN_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE",
    "GRANT", "REVOKE", "REPLACE", "LOAD", "CALL", "MERGE", "RENAME",
}


def validate_read_only(sql: str) -> str | None:
    """校验 SQL 只读。返回 None 表示合法，否则返回错误信息。"""
    stripped = sqlparse.format(sql, strip_comments=True).strip().rstrip(";")
    if not stripped:
        return "SQL 为空"

    statements = [s for s in sqlparse.parse(stripped) if str(s).strip()]
    if not statements:
        return "无法解析 SQL"
    if len(statements) > 1:
        return "禁止多条 SQL 语句"

    stmt = statements[0]
    # 1) 首关键字必须为只读类型
    first = stmt.token_first(skip_cm=True, skip_ws=True)
    keyword = (first.value if first is not None else "").strip().upper()
    if keyword not in READ_ONLY_KEYWORDS:
        return f"禁止执行非只读语句（{keyword or '未知'}）"

    # 2) 防御：遍历关键字 token，拒绝写操作关键字（忽略字符串/注释）
    for tok in stmt.flatten():
        if tok.ttype in T.Keyword and tok.value.upper() in FORBIDDEN_KEYWORDS:
            return f"检测到写操作关键字：{tok.value.upper()}"

    return None
