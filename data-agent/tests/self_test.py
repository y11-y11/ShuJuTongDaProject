"""系统自测：认证 / 问答(8 道种子题) / 会话 / 历史 / 评测 / 权限 / 用户管理。"""
import json
import sys

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> None:
    c = httpx.Client(base_url=BASE, timeout=10)

    # ===== 认证 =====
    r = c.post("/auth/login", json={"username": "admin", "password": "admin123456"})
    ok = r.status_code == 200 and r.json()["code"] == 0
    check("登录（正确密码）", ok)
    token = r.json()["data"]["access_token"]
    H = {"Authorization": f"Bearer {token}"}

    r = c.post("/auth/login", json={"username": "admin", "password": "wrong"})
    check("登录（错误密码→401）", r.status_code == 401)

    r = c.get("/auth/me", headers=H)
    check("当前用户 /auth/me", r.status_code == 200 and r.json()["data"]["role"] == "admin")

    # ===== 会话 =====
    r = c.post("/conversations", headers=H, json={"title": "自测会话"})
    check("创建会话", r.status_code == 200)
    cid = r.json()["data"]["id"]

    r = c.get("/conversations", headers=H)
    check("会话列表", r.status_code == 200 and r.json()["data"]["total"] >= 1)

    # ===== 问答（8 道种子题）=====
    questions = [
        ("华东区销售额前三的省份", None),
        ("2025年总销售额", 56900.0),
        ("订单总笔数", 12),
        ("客单价（平均订单金额）", 6650.0),
        ("广东的订单总金额", 8200.0),
        ("2025年各季度销售额", None),
        ("各会员等级的客户数", None),
        ("上海2025年的订单金额", 19600.0),
    ]
    passed = 0
    for q, expected in questions:
        result, err = run_query(c, H, q, cid)
        if result is not None and result.get("rows"):
            if expected is not None:
                # 校验首个数字单元格是否等于期望值
                flat = [x for row in result["rows"] for x in row if isinstance(x, (int, float))]
                hit = expected in flat
                check(f"问答: {q}", hit, f"结果 {result['rows'][:1]}")
            else:
                check(f"问答: {q}", True, f"结果 {result['rows'][:2]}")
            if expected is not None and expected in [x for row in result["rows"] for x in row if isinstance(x, (int, float))]:
                passed += 1
            elif expected is None:
                passed += 1
        else:
            check(f"问答: {q}", False, err or "空结果")
    print(f"\n  问答通过 {passed}/8")

    # ===== 历史 =====
    r = c.get("/history", headers=H)
    check("历史列表", r.status_code == 200 and r.json()["data"]["total"] >= 1)
    if r.json()["data"]["items"]:
        hid = r.json()["data"]["items"][0]["id"]
        r2 = c.get(f"/history/{hid}", headers=H)
        check("历史详情", r2.status_code == 200)

    # ===== 评测集 =====
    r = c.get("/eval/cases", headers=H)
    check("评测集列表", r.status_code == 200 and r.json()["data"]["total"] >= 8)

    # ===== 权限 =====
    r = c.get("/permissions", headers=H)
    check("权限列表", r.status_code == 200)

    # ===== 用户管理 =====
    r = c.get("/admin/users", headers=H)
    check("用户列表", r.status_code == 200 and r.json()["data"]["total"] >= 1)

    # ===== 清理 =====
    c.delete(f"/conversations/{cid}", headers=H)

    # 汇总
    total = len(results)
    ok = sum(1 for _, p, _ in results if p)
    print(f"\n===== 自测汇总：{ok}/{total} 通过 =====")
    for name, p, d in results:
        if not p:
            print(f"  FAIL: {name} — {d}")


def run_query(c: httpx.Client, H: dict, q: str, cid: str):
    result = None
    err = None
    try:
        with c.stream("POST", "/query", headers=H, json={"query": q, "session_id": cid}, timeout=120) as resp:
            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                e = json.loads(line[6:])
                if e["type"] == "result":
                    result = e.get("data")
                elif e["type"] == "error":
                    err = e.get("message")
    except Exception as ex:  # noqa: BLE001
        err = str(ex)
    return result, err


if __name__ == "__main__":
    sys.exit(main())
