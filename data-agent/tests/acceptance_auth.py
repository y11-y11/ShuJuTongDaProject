"""阶段 3 认证与用户管理 — 验收测试脚本（需先启动服务：uvicorn main:app）。

用法：python tests/acceptance_auth.py
依赖本地服务 http://127.0.0.1:8000，覆盖 FR-AUTH-001~005 与 FR-ADMIN-001~004。
"""
import secrets

import httpx

BASE = "http://127.0.0.1:8000/api/v1"

results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, cond, detail))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> None:
    client = httpx.Client(base_url=BASE, timeout=10)

    # ---------- FR-AUTH-001 登录 ----------
    r = client.post("/auth/login", json={"username": "admin", "password": "wrong-pass"})
    check("登录·密码错误→401", r.status_code == 401 and r.json()["code"] == 40100, f"http={r.status_code} code={r.json()['code']}")

    r = client.post("/auth/login", json={"username": "admin", "password": "admin123456"})
    ok_login = r.status_code == 200 and r.json()["code"] == 0
    data = r.json().get("data", {})
    check("登录·正确→双令牌", ok_login and data.get("access_token") and data.get("refresh_token"), f"role={data.get('user', {}).get('role')}")
    admin_access = data.get("access_token", "")
    admin_refresh = data.get("refresh_token", "")
    admin_id = data.get("user", {}).get("id", "")

    r = client.post("/auth/login", json={"username": "admin", "password": "abc"})  # 密码 < 6 位
    check("登录·密码过短→400", r.status_code == 400 and r.json()["code"] == 40000, f"http={r.status_code}")

    # ---------- FR-AUTH-003 当前用户 ----------
    r = client.get("/auth/me")
    check("me·无令牌→401", r.status_code == 401 and r.json()["code"] == 40102, f"http={r.status_code}")

    r = client.get("/auth/me", headers={"Authorization": f"Bearer {admin_access}"})
    me = r.json().get("data", {})
    check("me·有效令牌→200", r.status_code == 200 and me.get("username") == "admin" and me.get("role") == "admin", f"username={me.get('username')}")

    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    check("me·无效令牌→401", r.status_code == 401 and r.json()["code"] == 40102, f"http={r.status_code}")

    # ---------- FR-AUTH-002 令牌刷新 ----------
    r = client.post("/auth/refresh", json={"refresh_token": admin_refresh})
    check("刷新·refresh令牌→200", r.status_code == 200 and bool(r.json().get("data", {}).get("access_token")), f"http={r.status_code}")

    r = client.post("/auth/refresh", json={"refresh_token": admin_access})  # 用 access 冒充 refresh
    check("刷新·access冒充→401", r.status_code == 401, f"http={r.status_code} code={r.json()['code']}")

    r = client.post("/auth/refresh", json={"refresh_token": "garbage"})
    check("刷新·无效令牌→401", r.status_code == 401, f"http={r.status_code}")

    # ---------- FR-ADMIN-002 创建用户 ----------
    username = f"tester_{secrets.token_hex(4)}"
    r = client.post("/admin/users", headers={"Authorization": f"Bearer {admin_access}"}, json={
        "username": username, "password": "test123456", "role": "viewer", "display_name": "测试用户",
    })
    created = r.json().get("data", {})
    check("创建用户·admin→200", r.status_code == 200 and created.get("username") == username, f"id={created.get('id')}")
    viewer_id = created.get("id", "")

    r = client.post("/admin/users", headers={"Authorization": f"Bearer {admin_access}"}, json={
        "username": username, "password": "test123456", "role": "viewer",
    })
    check("创建用户·重名→400", r.status_code == 400 and r.json()["code"] == 40002, f"code={r.json()['code']}")

    r = client.post("/admin/users", headers={"Authorization": f"Bearer {admin_access}"}, json={
        "username": f"x_{secrets.token_hex(4)}", "password": "test123456", "role": "superuser",
    })
    check("创建用户·非法角色→400", r.status_code == 400 and r.json()["code"] == 40000, f"http={r.status_code}")

    # ---------- FR-ADMIN-001 用户列表 ----------
    r = client.get("/admin/users", headers={"Authorization": f"Bearer {admin_access}"})
    check("用户列表·admin→200", r.status_code == 200 and r.json()["data"]["total"] >= 2, f"total={r.json()['data']['total']}")

    r = client.get("/admin/users", params={"keyword": username}, headers={"Authorization": f"Bearer {admin_access}"})
    check("用户列表·关键字筛选", r.status_code == 200 and r.json()["data"]["total"] == 1, f"total={r.json()['data']['total']}")

    # ---------- FR-ADMIN-003 修改角色 ----------
    r = client.put(f"/admin/users/{viewer_id}/role", headers={"Authorization": f"Bearer {admin_access}"}, json={"role": "analyst"})
    check("改角色·→analyst→200", r.status_code == 200 and r.json()["data"]["role"] == "analyst", f"role={r.json()['data']['role']}")

    r = client.put(f"/admin/users/{admin_id}/role", headers={"Authorization": f"Bearer {admin_access}"}, json={"role": "viewer"})
    check("改角色·改本人→403", r.status_code == 403 and r.json()["code"] == 40300, f"http={r.status_code}")

    # ---------- FR-ADMIN-004 启用/禁用 ----------
    r = client.put(f"/admin/users/{viewer_id}/status", headers={"Authorization": f"Bearer {admin_access}"}, json={"is_active": False})
    check("禁用·→403后登录", r.status_code == 200 and r.json()["data"]["is_active"] is False, f"http={r.status_code}")

    r = client.post("/auth/login", json={"username": username, "password": "test123456"})
    check("登录·已禁用账号→403", r.status_code == 403 and r.json()["code"] == 40301, f"http={r.status_code} code={r.json()['code']}")

    r = client.put(f"/admin/users/{admin_id}/status", headers={"Authorization": f"Bearer {admin_access}"}, json={"is_active": False})
    check("禁用·禁本人→403", r.status_code == 403 and r.json()["code"] == 40300, f"http={r.status_code}")

    r = client.put(f"/admin/users/{viewer_id}/status", headers={"Authorization": f"Bearer {admin_access}"}, json={"is_active": True})
    check("启用·恢复→200", r.status_code == 200 and r.json()["data"]["is_active"] is True, f"http={r.status_code}")

    # ---------- FR-AUTH-004 修改密码 ----------
    r = client.post("/auth/login", json={"username": username, "password": "test123456"})
    viewer_access = r.json().get("data", {}).get("access_token", "")

    r = client.put("/auth/password", headers={"Authorization": f"Bearer {viewer_access}"}, json={"old_password": "wrongpass", "new_password": "newpass123"})
    check("改密·原密码错→400", r.status_code == 400 and r.json()["code"] == 40001, f"http={r.status_code} code={r.json()['code']}")

    r = client.put("/auth/password", headers={"Authorization": f"Bearer {viewer_access}"}, json={"old_password": "test123456", "new_password": "newpass123"})
    check("改密·正确→200", r.status_code == 200, f"http={r.status_code}")

    r = client.post("/auth/login", json={"username": username, "password": "test123456"})
    check("改密·旧密码失效→401", r.status_code == 401, f"http={r.status_code}")

    r = client.post("/auth/login", json={"username": username, "password": "newpass123"})
    check("改密·新密码可登录→200", r.status_code == 200, f"http={r.status_code}")

    # ---------- FR-AUTH-005 角色访问控制 ----------
    r = client.get("/admin/users", headers={"Authorization": f"Bearer {viewer_access}"})
    check("越权·viewer访问admin接口→403", r.status_code == 403 and r.json()["code"] == 40300, f"http={r.status_code}")

    r = client.put("/admin/users/nonexistent-id/role", headers={"Authorization": f"Bearer {admin_access}"}, json={"role": "viewer"})
    check("改角色·不存在用户→404", r.status_code == 404 and r.json()["code"] == 40400, f"http={r.status_code}")

    client.close()

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n===== 结果：{passed}/{len(results)} 通过 =====")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
