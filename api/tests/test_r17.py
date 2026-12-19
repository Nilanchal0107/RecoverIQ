"""R17 Role Permissions: AC1, AC2, AC3, AC4, AC6 and the BR6 sessions (Test Plan §2)."""
import uuid

import pytest
from fastapi.routing import APIRoute

from app import main
from app.domain import agent_auth_service
from app.domain.permissions import DEFAULT_RANKS, NON_USER_OPERATIONS, RANK_PERMISSIONS, permissions_of
from app.seed import seed_lender
from tests import matrix_doc
from tests.conftest import PASSWORD, events, sign_in, token_for

DOC_ROWS = matrix_doc.read()
CELLS = [(role, op) for op in sorted(DOC_ROWS, key=lambda o: int(o[1:])) for role in matrix_doc.ROLES]


def add_user(conn, lender, role, unit=None, key=None) -> uuid.UUID:
    key = key or f"{role.lower()}.{uuid.uuid4().hex[:6]}"
    return conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, email) VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (lender, role, unit, f"{key} (synthetic)", f"{key}@test.example"),
    ).fetchone()["id"]


def branch_names(client, headers):
    r = client.get("/api/org-units", headers=headers)
    assert r.status_code == 200, r.text
    return sorted(b["name"] for reg in r.json()["regions"] for b in reg["branches"])


# R17-AC1 ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("role", "op"), CELLS, ids=[f"{r}-{o}" for r, o in CELLS])
def test_r17_ac1_each_role_holds_each_operation_exactly_as_the_matrix_says(role, op):
    """One generated test for each cell of the matrix in API Contracts §3 and §4."""
    rank = DEFAULT_RANKS.get(role)
    assert (op in permissions_of(role, rank)) == (role in matrix_doc.roles_of(op, DOC_ROWS))


def test_r17_ac1_the_code_and_the_note_name_the_same_operations():
    user_ops = {op for op in DOC_ROWS if matrix_doc.roles_of(op, DOC_ROWS)}
    assert set(RANK_PERMISSIONS) | {"O89"} == user_ops  # O89 belongs to the setup account only
    assert NON_USER_OPERATIONS == set(DOC_ROWS) - user_ops


def api_routes(routes=None) -> list[APIRoute]:
    """Every API route, also the routes of included routers (FastAPI keeps them in `original_router`)."""
    found = []
    for route in main.app.routes if routes is None else routes:
        if isinstance(route, APIRoute):
            found.append(route)
        elif hasattr(route, "original_router"):
            found += api_routes(route.original_router.routes)
    return found


def test_r17_ac1_the_route_walk_finds_every_operation_in_the_openapi_document():
    in_openapi = {op["operationId"] for path in main.app.openapi()["paths"].values() for op in path.values()}
    assert {r.operation_id for r in api_routes()} == in_openapi


def _permission_of(route: APIRoute) -> str | None:
    stack = list(route.dependant.dependencies)
    while stack:
        dep = stack.pop()
        if hasattr(dep.call, "permission"):
            return dep.call.permission
        stack.extend(dep.dependencies)
    return None


def test_r17_ac1_each_route_declares_the_permission_of_its_operation():
    routes = api_routes()
    assert routes
    for route in routes:
        assert route.operation_id in DOC_ROWS, f"{route.path} has no operation ID from API Contracts"
        no_user = {"O1", "O45"} | NON_USER_OPERATIONS
        expected = None if route.operation_id in no_user else route.operation_id
        assert _permission_of(route) == expected, route.path


# A request for each built route. For an allowed role, none of them reaches a scope check, so a 403 can only
# come from the permission check.
REQUESTS = {
    "O24": ("GET", "/api/audit-events", None),
    "O25": ("POST", "/api/audit-events/verify", {}),
    "O42": ("GET", "/api/org-units", None),
    "O46": ("POST", "/api/auth/logout", None),
    "O47": ("GET", "/api/me", None),
    "O80": ("GET", "/api/users", None),
    "O81": ("POST", "/api/users", {}),
    "O82": ("PATCH", f"/api/users/{uuid.uuid4()}", {"name": "x"}),
    "O89": ("POST", "/api/setup/first-exec", {}),
    "O3": ("GET", "/api/cases", None),
    "O4": ("GET", f"/api/cases/{uuid.uuid4()}", None),
    "O10": ("GET", f"/api/cases/{uuid.uuid4()}/events", None),
    "O9": ("POST", f"/api/cases/{uuid.uuid4()}/unmask", {"field": "PHONE", "reason": "R17-AC1 check"}),
    "O5": (
        "POST",
        f"/api/cases/{uuid.uuid4()}/track-override",
        {"version": 1, "track": "DIGITAL", "reason_code": "HARDSHIP"},
    ),
    "O50": ("POST", f"/api/cases/{uuid.uuid4()}/track-override/clear", {"version": 1}),
    "O51": ("POST", f"/api/cases/{uuid.uuid4()}/close", {"version": 1, "close_reason": "SETTLED", "reason": "R17-AC1 check"}),
    "O94": ("GET", f"/api/portfolios/{uuid.uuid4()}/rules", None),
    "O17": ("PUT", f"/api/portfolios/{uuid.uuid4()}/rules/TRACK_THRESHOLD", {"params": {"threshold": 70}}),
    "O73": (
        "POST",
        f"/api/portfolios/{uuid.uuid4()}/default-rule/preview",
        {"params": {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 90}, "overdue_amount_gte": {"on": False, "value": None}}},
    ),
    "O21": (
        "PUT",
        f"/api/portfolios/{uuid.uuid4()}/default-rule",
        {
            "params": {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 90}, "overdue_amount_gte": {"on": False, "value": None}},
            "preview_id": str(uuid.uuid4()),
        },
    ),
    "O26": ("POST", "/api/imports", None),
    "O90": ("GET", f"/api/imports/{uuid.uuid4()}", None),
    "O44": ("PUT", "/api/demo/simulated-time", {"simulated_now": None}),
    "O65": ("PUT", f"/api/org-units/{uuid.uuid4()}/pincodes", None),
    "O85": ("GET", "/api/agencies", None),
    "O86": ("POST", "/api/agencies", {}),
    "O87": ("PATCH", f"/api/agencies/{uuid.uuid4()}", {}),
    "O88": ("GET", "/api/agencies/export.csv", None),
    "O93": ("GET", "/api/settings", None),
    "O18": ("PUT", "/api/settings/unit_costs", {"value": {}}),
    "O104": ("POST", "/api/portfolios", {}),
    "O6": ("POST", f"/api/cases/{uuid.uuid4()}/nudges", {"template_key": "REMINDER"}),
    "O91": ("GET", "/api/demo/inbox", None),
    "O11": ("POST", "/api/allocations/run", {}),
    "O60": ("POST", "/api/allocations/confirm", {}),
    "O61": ("POST", "/api/allocations/discard", {}),
    "O12": ("POST", "/api/allocations/reassign", {}),
    "O62": ("POST", f"/api/allocations/{uuid.uuid4()}/posted-on", {}),
    "O64": ("GET", "/api/allocations/needs-attention", None),
    "O13": ("GET", "/api/agents", None),
    "O63": ("PATCH", f"/api/agents/{uuid.uuid4()}", {}),
    "O28": ("GET", "/api/sync/pull?schema_version=6", None),
    "O31": ("PUT", f"/api/notes/{uuid.uuid4()}/audio", None),
    "O57": ("GET", f"/api/notes/{uuid.uuid4()}/audio", None),
    "O58": ("GET", f"/api/notes/{uuid.uuid4()}/transcript-versions", None),
    "O59": ("POST", f"/api/notes/{uuid.uuid4()}/transcript-versions", {"text": "R17-AC1 check"}),
    "O30": ("POST", "/api/sync/push", {"rows": []}),
    "O7": ("POST", f"/api/cases/{uuid.uuid4()}/payment-links", {"purpose": "QR"}),
    "O66": ("GET", "/api/payments/pending", None),
    "O107": ("POST", f"/api/cases/{uuid.uuid4()}/cash-check", {"amount": 10_000}),
    "O32": ("POST", f"/api/payments/{uuid.uuid4()}/deposit-confirmation", {"bank_ref": "UTR-SYN-1"}),
    "O67": ("POST", f"/api/payments/{uuid.uuid4()}/deposit-rejection", {"reason": "R17-AC1 check"}),
    "O69": ("GET", "/api/visits", None),
    "O52": ("POST", f"/api/cases/{uuid.uuid4()}/promises", {"version": 1, "amount": 10_000, "due_date": "2026-12-20"}),
    "O53": ("POST", f"/api/promises/{uuid.uuid4()}/cancel", {"version": 1, "reason": "R17-AC1 check"}),
    "O54": ("POST", f"/api/cases/{uuid.uuid4()}/disputes", {"version": 1, "type": "PAID_CLAIM"}),
    "O14": ("GET", "/api/escalations", None),
    "O15": ("POST", f"/api/escalations/{uuid.uuid4()}/actions", {"next_action": "R17-AC1 check"}),
    "O72": ("POST", f"/api/escalations/{uuid.uuid4()}/close", {}),
    "O71": ("GET", "/api/disputes", None),
    "O16": ("POST", f"/api/disputes/{uuid.uuid4()}/resolve", {"outcome": "RESOLVED_FOR_LENDER", "resolution_note": "R17-AC1 check"}),
    "O70": ("POST", f"/api/visits/{uuid.uuid4()}/review", {"result": "ACCEPTED", "note": "Verified in branch"}),
    "O29": ("POST", "/api/calls", {"case_id": str(uuid.uuid4())}),
    "O55": ("POST", f"/api/calls/{uuid.uuid4()}/end", {}),
    "O56": ("GET", f"/api/recordings/{uuid.uuid4()}/audio", None),
    "O2": ("GET", "/api/dashboards/summary", None),
    "O49": ("GET", "/api/dashboards/live", None),
    "O22": ("GET", "/api/sentiment", None),
    "O78": ("POST", "/api/sentiment/run", None),
    "O19": ("GET", "/api/learning/proposals", None),
    "O76": ("POST", "/api/learning/proposals", {"portfolio_id": str(uuid.uuid4()), "kind": "TRACK_THRESHOLD",
                                                "params": {"threshold": 70}}),
    "O20": ("POST", f"/api/learning/proposals/{uuid.uuid4()}/decision", {"decision": "REJECT", "reason": "Synthetic"}),
    "O77": ("POST", "/api/learning/run", None),
    "O23": ("GET", "/api/leaderboard", None),
    "O8": ("GET", f"/api/cases/{uuid.uuid4()}/evidence-pack", None),
    "O92": ("GET", "/api/exports/due-diligence", None),
    "O79": ("GET", f"/api/leaderboard/agents/{uuid.uuid4()}/events", None),
}
HTTP_CELLS = [(role, op) for op in REQUESTS for role in matrix_doc.ROLES]


def test_r17_ac1_every_built_route_with_a_token_has_a_request_here():
    built = {r.operation_id for r in api_routes()} - {"O1", "O45"} - NON_USER_OPERATIONS
    assert built == set(REQUESTS), "Add one request for each new route to REQUESTS, so that R17-AC1 tests it"


@pytest.mark.parametrize(("role", "op"), HTTP_CELLS, ids=[f"{r}-{o}" for r, o in HTTP_CELLS])
def test_r17_ac1_the_server_allows_or_refuses_each_built_route_as_the_matrix_says(conn, client, role, op):
    a = seed_lender(conn, "alpha", PASSWORD)
    branch, region = a["branches"]["Alpha"], a["regions"]["North"]
    unit = {"AGENT": branch, "L2": branch, "L1": region}.get(role)
    user = add_user(conn, a["lender"], role, unit)
    headers = token_for(conn, user)
    method, path, body = REQUESTS[op]
    if op == "O26":
        # A malformed CSV makes an allowed request return MISSING_HEADER without inserting rows.
        r = client.post(path, headers=headers, files={"file": ("bad.csv", b"bad", "text/csv")},
                        data={"is_synthetic": "true"})
    elif op == "O49" and role in matrix_doc.roles_of(op, DOC_ROWS):
        with client.stream("GET", path, headers=headers) as stream_resp:
            next(stream_resp.iter_lines(), None)
            assert stream_resp.status_code != 403
        return
    else:
        r = client.request(method, path, headers=headers, json=body)
    if role in matrix_doc.roles_of(op, DOC_ROWS):
        assert r.status_code != 403, r.text
    else:
        assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN")


# R17-AC2 ------------------------------------------------------------------------------------------------


def test_r17_ac2_each_role_sees_only_its_scope(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    seed_lender(conn, "beta", PASSWORD)  # a second lender that nobody in `alpha` may see
    conn.commit()
    email = lambda key: a["users"][key][1]

    assert branch_names(client, sign_in(client, email("exec"))) == ["North Alpha", "North Bravo", "South Charlie", "South Delta"]
    assert branch_names(client, sign_in(client, email("l1.north"))) == ["North Alpha", "North Bravo"]
    assert branch_names(client, sign_in(client, email("l1.south"))) == ["South Charlie", "South Delta"]
    assert branch_names(client, sign_in(client, email("l2.alpha"))) == ["North Alpha"]
    assert branch_names(client, sign_in(client, email("l2.delta"))) == ["South Delta"]
    # Every unit in every response belongs to lender alpha: beta's ids never appear.
    beta_ids = {str(r["id"]) for r in conn.execute("SELECT id FROM org_unit WHERE lender_id <> %s", (a["lender"],))}
    body = client.get("/api/org-units", headers=sign_in(client, email("exec"))).text
    assert not any(i in body for i in beta_ids)


def test_r17_ac2_user_list_shows_each_manager_only_their_scope(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)
    conn.commit()
    names = lambda h: sorted(u["name"] for u in client.get("/api/users", headers=h).json())

    assert names(sign_in(client, a["users"]["l1.north"][1])) == [
        "l1.north (synthetic)", "l2.alpha (synthetic)", "l2.bravo (synthetic)",
    ]
    exec_names = names(sign_in(client, a["users"]["exec"][1]))
    assert len(exec_names) == 7 and not any(e in str(exec_names) for _, e in b["users"].values())


# R17-AC3 ------------------------------------------------------------------------------------------------


def test_r17_ac3_swapping_l1_and_l2_ranks_swaps_their_powers(conn, client):
    """O80 (the user list) belongs to rank 3 and up. A swap of the L1 and L2 ranks moves it from L1 to L2."""
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    l1, l2 = sign_in(client, a["users"]["l1.north"][1]), sign_in(client, a["users"]["l2.alpha"][1])
    status = lambda: (client.get("/api/users", headers=l1).status_code, client.get("/api/users", headers=l2).status_code)

    assert status() == (200, 403)
    conn.execute(
        "INSERT INTO lender_setting (lender_id, key, version, value) VALUES (%s, 'role_ranks', 1, %s::jsonb)",
        (a["lender"], '{"AGENT": 1, "L2": 3, "L1": 2, "EXEC": 4}'),
    )
    conn.commit()
    assert status() == (403, 200)


# R17-AC4 ------------------------------------------------------------------------------------------------


def new_user(role, unit=None, **extra):
    return {"role": role, "org_unit_id": str(unit) if unit else None, "name": f"New {role} (synthetic)",
            "email": f"new.{role.lower()}.{uuid.uuid4().hex[:6]}@alpha.example", **extra}


def test_r17_ac4_nobody_grants_a_role_at_or_above_their_own(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    north, south = a["regions"]["North"], a["regions"]["South"]
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    ex = sign_in(client, a["users"]["exec"][1])
    code = lambda r: (r.status_code, r.json().get("code"))

    assert code(client.post("/api/users", headers=l1, json=new_user("L1", north))) == (403, "RANK_TOO_HIGH")
    assert code(client.post("/api/users", headers=l1, json=new_user("EXEC"))) == (403, "RANK_TOO_HIGH")
    assert code(client.post("/api/users", headers=ex, json=new_user("EXEC"))) == (403, "RANK_TOO_HIGH")
    assert code(client.post("/api/users", headers=l2, json=new_user("L2", a["branches"]["Alpha"]))) == (403, "FORBIDDEN")
    # Below their rank, but the matrix does not give it to them: the Executive manages L1 users only.
    assert code(client.post("/api/users", headers=ex, json=new_user("L2", a["branches"]["Alpha"]))) == (403, "FORBIDDEN")
    # Below their rank and in the matrix, but out of scope: a branch of another region.
    assert code(client.post("/api/users", headers=l1, json=new_user("L2", a["branches"]["Charlie"]))) == (403, "FORBIDDEN")
    # A peer with the same rank cannot be changed either.
    peer = client.post("/api/users", headers=ex, json=new_user("L1", north)).json()
    assert code(client.patch(f"/api/users/{peer['id']}", headers=l1, json={"state": "DEACTIVATED"})) == (403, "RANK_TOO_HIGH")

    made = client.post("/api/users", headers=l1, json=new_user("L2", a["branches"]["Bravo"], phone="+919800000021"))
    assert made.status_code == 201, made.text
    assert (made.json()["role"], made.json()["created_by"]) == ("L2", str(a["users"]["l1.north"][0]))
    sign_in(client, made.json()["email"], made.json()["initial_password"])  # the one-time password works
    assert "initial_password" not in client.get("/api/users", headers=l1).text
    assert code(client.post("/api/users", headers=ex, json=new_user("L1", south))) == (201, None)


def test_r17_ac4_setup_account_is_disabled_after_it_creates_the_first_executive(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD, with_exec=False)
    conn.commit()
    setup_id, setup_email = a["users"]["setup"]
    setup = sign_in(client, setup_email)
    me = client.get("/api/me", headers=setup).json()
    assert (me["role"], me["rank"], me["permissions"]) == ("SETUP", None, ["O1", "O45", "O46", "O47", "O89"])
    assert client.post("/api/users", headers=setup, json=new_user("L1", a["regions"]["North"])).status_code == 403

    r = client.post("/api/setup/first-exec", headers=setup, json={"name": "First Exec (synthetic)", "email": "First.Exec@Alpha.example"})
    assert r.status_code == 201, r.text
    first = r.json()
    assert (first["role"], first["email"], first["created_by"]) == ("EXEC", "first.exec@alpha.example", str(setup_id))
    assert conn.execute("SELECT state FROM app_user WHERE id = %s", (setup_id,)).fetchone()["state"] == "DEACTIVATED"
    assert client.get("/api/me", headers=setup).status_code == 401  # its session ended at once
    assert client.post("/api/auth/login", json={"email": setup_email, "password": PASSWORD}).status_code == 401
    sign_in(client, first["email"], first["initial_password"])

    # A second setup account for the same lender cannot make a second "first" Executive.
    second = add_user(conn, a["lender"], "SETUP")
    r = client.post("/api/setup/first-exec", headers=token_for(conn, second), json={"name": "X", "email": "x@alpha.example"})
    assert (r.status_code, r.json()["code"]) == (409, "ALREADY_DONE")
    assert [e["action"] for e in events(conn, a["lender"]) if e["action"] == "FIRST_EXEC_CREATED"] == ["FIRST_EXEC_CREATED"]


def test_r17_ac4_each_user_change_is_one_audit_event(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    actor_id, actor_email = a["users"]["l1.north"]
    l1 = sign_in(client, actor_email)
    count = lambda: len(events(conn, a["lender"]))

    def one_event(action, call):
        before = count()
        r = call()
        assert r.status_code in (200, 201), r.text
        new = events(conn, a["lender"])[before:]
        assert [(e["action"], e["actor_id"], e["entity_id"]) for e in new] == [(action, actor_id, uuid.UUID(r.json()["id"]))]
        return r.json()

    made = one_event("USER_CREATED", lambda: client.post("/api/users", headers=l1, json=new_user("L2", a["branches"]["Alpha"])))
    target = f"/api/users/{made['id']}"
    one_event("USER_UPDATED", lambda: client.patch(target, headers=l1, json={"name": "Renamed (synthetic)", "org_unit_id": str(a["branches"]["Bravo"])}))
    their_token = sign_in(client, made["email"], made["initial_password"])
    one_event("USER_DEACTIVATED", lambda: client.patch(target, headers=l1, json={"state": "DEACTIVATED"}))

    assert client.get("/api/me", headers=their_token).status_code == 401  # deactivation ends their sessions
    before = count()
    assert client.patch(target, headers=l1, json={"state": "DEACTIVATED"}).json()["code"] == "ALREADY_DONE"
    assert client.patch(target, headers=l1, json={"role": "AGENT"}).status_code == 400  # roles do not change
    assert client.post("/api/users", headers=l1, json=new_user("AGENT", a["branches"]["Alpha"])).json()["code"] == "VALIDATION_FAILED"
    assert count() == before  # refused requests change nothing, so they write no event


# R17-AC6 ------------------------------------------------------------------------------------------------

SESSION = {"O1", "O45", "O46"}  # sign-in, refresh and logout change only the user's own session
READ_ONLY_POSTS = {"O25"}  # the chain check reads the chain and changes nothing


def test_r17_ac6_the_executive_holds_no_write_except_l1_users_and_hand_drafts():
    writes = {op for op, (method, _) in DOC_ROWS.items() if method != "GET"} - SESSION - READ_ONLY_POSTS
    assert writes & permissions_of("EXEC", DEFAULT_RANKS["EXEC"]) == {"O20", "O81", "O82"}


def test_r17_ac6_the_executive_creates_and_deactivates_l1_users_but_edits_nobody(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    ex = sign_in(client, a["users"]["exec"][1])
    l1_id = a["users"]["l1.north"][0]
    l2_id = a["users"]["l2.alpha"][0]

    for change in ({"name": "Renamed"}, {"phone": "+919800000021"}, {"name": "Renamed", "state": "DEACTIVATED"}):
        r = client.patch(f"/api/users/{l1_id}", headers=ex, json=change)
        assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN"), change
    r = client.patch(f"/api/users/{l2_id}", headers=ex, json={"state": "DEACTIVATED"})
    assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN")

    made = client.post("/api/users", headers=ex, json=new_user("L1", a["regions"]["South"]))
    assert made.status_code == 201, made.text
    r = client.patch(f"/api/users/{l1_id}", headers=ex, json={"state": "DEACTIVATED"})
    assert (r.status_code, r.json()["state"]) == (200, "DEACTIVATED")
    me = client.get("/api/me", headers=ex).json()
    assert me["user_roles"] == {"manage": ["L1"], "edit": []}


# R17-BR6 sessions -----------------------------------------------------------------------------------------


def test_r17_br6_sign_in_rejects_bad_password_and_unsigned_requests(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    r = client.post("/api/auth/login", json={"email": a["users"]["exec"][1], "password": "wrong"})
    assert (r.status_code, r.json()["code"]) == (401, "BAD_CREDENTIALS")
    r = client.post("/api/auth/login", json={"email": "nobody@alpha.example", "password": "x"})
    assert (r.status_code, r.json()["code"]) == (401, "BAD_CREDENTIALS")
    assert client.get("/api/me").json()["code"] == "UNAUTHENTICATED"
    me = client.get("/api/me", headers=sign_in(client, a["users"]["l2.alpha"][1].upper())).json()  # email case is ignored
    assert (me["role"], me["rank"], me["scope"]["kind"], me["lender"]["is_synthetic"]) == ("L2", 2, "BRANCH", True)
    assert me["user_roles"] == {"manage": [], "edit": []}


def test_r17_br6_agents_cannot_sign_in_on_the_web(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    agent = add_user(conn, a["lender"], "AGENT", a["branches"]["Alpha"], key="agent.one")
    conn.execute("UPDATE app_user SET password_hash = (SELECT password_hash FROM app_user WHERE role = 'EXEC') WHERE id = %s", (agent,))
    conn.commit()
    r = client.post("/api/auth/login", json={"email": "agent.one@test.example", "password": PASSWORD})
    assert (r.status_code, r.json()["code"]) == (401, "BAD_CREDENTIALS")


def test_r17_br6_refresh_gives_a_new_pair_and_the_old_refresh_token_stops(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    first = client.post("/api/auth/login", json={"email": a["users"]["l1.north"][1], "password": PASSWORD}).json()
    assert first["expires_in"] == 15 * 60
    second = client.post("/api/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert second.status_code == 200, second.text
    assert second.json()["refresh_token"] != first["refresh_token"]
    assert client.post("/api/auth/refresh", json={"refresh_token": first["refresh_token"]}).status_code == 401
    assert client.get("/api/me", headers={"Authorization": "Bearer " + second.json()["access_token"]}).status_code == 200


def test_r17_br6_session_ends_12_hours_after_sign_in(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    pair = client.post("/api/auth/login", json={"email": a["users"]["l1.north"][1], "password": PASSWORD}).json()
    hours = conn.execute(
        "SELECT extract(epoch FROM expires_at - created_at) / 3600 AS h FROM web_session"
    ).fetchone()["h"]
    assert round(hours, 3) == 12
    conn.execute("UPDATE web_session SET expires_at = now() - interval '1 second'")
    conn.commit()
    assert client.get("/api/me", headers={"Authorization": "Bearer " + pair["access_token"]}).status_code == 401
    assert client.post("/api/auth/refresh", json={"refresh_token": pair["refresh_token"]}).status_code == 401


def test_r17_br6_logout_ends_the_session_at_once(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    pair = client.post("/api/auth/login", json={"email": a["users"]["l2.alpha"][1], "password": PASSWORD}).json()
    headers = {"Authorization": "Bearer " + pair["access_token"]}
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/me", headers=headers).status_code == 401
    assert client.post("/api/auth/refresh", json={"refresh_token": pair["refresh_token"]}).status_code == 401


def test_tk13_agent_otp_register_second_device_revokes_first(conn, client, monkeypatch):
    lender = seed_lender(conn, "mobile", PASSWORD)
    branch = conn.execute(
        "SELECT id FROM org_unit WHERE lender_id = %s AND kind = 'BRANCH' LIMIT 1",
        (lender["lender"],),
    ).fetchone()["id"]
    agent = conn.execute(
        """
        INSERT INTO app_user (lender_id, role, org_unit_id, name, phone)
        VALUES (%s, 'AGENT', %s, 'Mobile Agent (synthetic)', '+919800000099')
        RETURNING *
        """,
        (lender["lender"], branch),
    ).fetchone()
    conn.commit()

    monkeypatch.setattr(agent_auth_service.secrets, "randbelow", lambda _n: 123456)
    monkeypatch.setattr(agent_auth_service, "_send_otp", lambda _phone, _otp: None)
    assert client.post("/api/auth/device/otp", json={"phone": "+919800000099"}).status_code == 202
    first = client.post(
        "/api/auth/device/register",
        json={"phone": "+919800000099", "otp": "123456", "device_uid": "phone-one"},
    )
    assert first.status_code == 201, first.text

    assert client.post("/api/auth/device/otp", json={"phone": "+919800000099"}).status_code == 202
    second = client.post(
        "/api/auth/device/register",
        json={"phone": "+919800000099", "otp": "123456", "device_uid": "phone-two"},
    )
    assert second.status_code == 201, second.text
    old_headers = {"Authorization": "Bearer " + first.json()["access_token"]}
    assert client.get("/api/me", headers=old_headers).status_code == 401


def _agent(conn, phone):
    lender = seed_lender(conn, "mobile" + phone[-4:], PASSWORD)
    branch = conn.execute(
        "SELECT id FROM org_unit WHERE lender_id = %s AND kind = 'BRANCH' LIMIT 1", (lender["lender"],)
    ).fetchone()["id"]
    user = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) "
        "VALUES (%s, 'AGENT', %s, 'Mobile Agent (synthetic)', %s) RETURNING *",
        (lender["lender"], branch, phone),
    ).fetchone()
    conn.commit()
    return user


def _otp(client, monkeypatch, phone):
    monkeypatch.setattr(agent_auth_service.secrets, "randbelow", lambda _n: 123456)
    monkeypatch.setattr(agent_auth_service, "_send_otp", lambda _p, _o: None)
    assert client.post("/api/auth/device/otp", json={"phone": phone}).status_code == 202


def test_tk13_wrong_otp_is_rejected(conn, client, monkeypatch):
    _agent(conn, "+919800000081")
    _otp(client, monkeypatch, "+919800000081")
    bad = client.post("/api/auth/device/register", json={"phone": "+919800000081", "otp": "000000", "device_uid": "p"})
    assert bad.status_code == 401 and bad.json()["code"] == "BAD_CREDENTIALS"


def test_tk13_expired_otp_is_rejected(conn, client, monkeypatch):
    user = _agent(conn, "+919800000082")
    _otp(client, monkeypatch, "+919800000082")
    conn.execute("UPDATE agent_otp_challenge SET expires_at = now() - interval '1 minute' WHERE user_id = %s", (user["id"],))
    conn.commit()
    res = client.post("/api/auth/device/register", json={"phone": "+919800000082", "otp": "123456", "device_uid": "p"})
    assert res.status_code == 401


def test_tk13_refresh_lasts_30_days_and_revoked_device_is_named(conn, client, monkeypatch):
    user = _agent(conn, "+919800000083")
    _otp(client, monkeypatch, "+919800000083")
    first = client.post("/api/auth/device/register", json={"phone": "+919800000083", "otp": "123456", "device_uid": "one"}).json()
    # 29 days in: still signed in (R17-AC5)
    conn.execute("UPDATE agent_device SET expires_at = now() + interval '1 day' WHERE user_id = %s", (user["id"],))
    conn.commit()
    ok = client.post("/api/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert ok.status_code == 200, ok.text
    # a second phone revokes the first; its refresh names the reason
    _otp(client, monkeypatch, "+919800000083")
    client.post("/api/auth/device/register", json={"phone": "+919800000083", "otp": "123456", "device_uid": "two"})
    revoked = client.post("/api/auth/refresh", json={"refresh_token": ok.json()["refresh_token"]})
    assert revoked.status_code == 401 and revoked.json()["code"] == "DEVICE_REVOKED"


def test_r17_br6_demo_otp_shows_in_demo_inbox_unless_on_allow_list(conn, client, monkeypatch):
    from app.core import config

    _agent(conn, "+919800000084")  # its lender is in demo mode (seed_lender)
    sent = []
    monkeypatch.setattr(agent_auth_service.secrets, "randbelow", lambda _n: 123456)
    monkeypatch.setattr(agent_auth_service, "_send_otp", lambda p, o: sent.append((p, o)))
    assert client.post("/api/auth/device/otp", json={"phone": "+919800000084"}).status_code == 202
    assert sent == []  # not on the allow-list: never sent (R17-BR6)
    l1 = sign_in(client, "l1.north@mobile0084.example")
    otps = client.get("/api/demo/inbox", headers=l1).json()["otps"]
    assert [(o["phone"], o["otp"]) for o in otps] == [("+919800000084", "123456")]
    reg = client.post("/api/auth/device/register", json={"phone": "+919800000084", "otp": "123456", "device_uid": "p"})
    assert reg.status_code == 201, reg.text
    assert client.get("/api/demo/inbox", headers=l1).json()["otps"] == []  # cleared once used

    monkeypatch.setattr(config, "DEMO_ALLOW_LIST_PHONES", frozenset({"+919800000084"}))  # a team phone: sent by SMS
    assert client.post("/api/auth/device/otp", json={"phone": "+919800000084"}).status_code == 202
    assert sent == [("+919800000084", "123456")]
    assert client.get("/api/demo/inbox", headers=l1).json()["otps"] == []
