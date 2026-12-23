"""车间工单状态流转审计：事件写入、时间线接口、权限与边界行为测试。"""
import json
import re
from datetime import datetime

import pytest

from app.database import SessionLocal
from app.models import BomItem, BomRecord, Project, User, WorkOrder, WorkOrderEvent

WORK_ORDERS = "/api/v1/work-orders"

STATUS_LABELS = {
    "pending": "待生产",
    "in_progress": "生产中",
    "completed": "已完成",
    "cancelled": "已取消",
}

# 前端业务允许的迁移：服务端必须逐条放行并写入审计事件
ALLOWED_TRANSITIONS = [
    ("pending", "in_progress"),
    ("in_progress", "completed"),
    ("pending", "cancelled"),
    ("in_progress", "cancelled"),
    ("cancelled", "pending"),
]

# 前端按钮不会产生、服务端必须拦截的迁移
ILLEGAL_TRANSITIONS = [
    ("pending", "completed"),
    ("completed", "pending"),
    ("completed", "in_progress"),
    ("completed", "cancelled"),
    ("cancelled", "in_progress"),
    ("cancelled", "completed"),
    ("in_progress", "pending"),
]


def _tokens(register, auth_headers):
    register("admin", "admin")
    register("designer", "designer")
    register("maker", "pattern_maker")
    return {
        "admin": auth_headers("admin"),
        "designer": auth_headers("designer"),
        "maker": auth_headers("maker"),
    }


def _create_order(client, headers, **overrides):
    payload = {
        "title": "春季网布跑鞋",
        "quantity": 100,
        "workshop": "成型一车间",
        "priority": "normal",
        "assignee": "张师傅",
        "remark": "侧面冲孔，鞋头加固",
        "due_date": "2026-12-31",
    }
    payload.update(overrides)
    response = client.post(WORK_ORDERS, headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _events(client, order_id, headers):
    response = client.get(f"{WORK_ORDERS}/{order_id}/events", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_create_work_order_records_created_event(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    maker_id = client.get("/api/v1/auth/me", headers=maker).json()["id"]

    order = _create_order(client, maker, status="in_progress")
    data = _events(client, order["id"], maker)

    assert data["total"] == 1
    event = data["items"][0]
    assert event["work_order_id"] == order["id"]
    assert event["action"] == "created"
    assert event["from_status"] is None
    assert event["to_status"] == "in_progress"
    assert event["operator_id"] == maker_id
    assert event["operator_name"] == "maker"
    assert event["detail"] == "创建工单"
    assert datetime.fromisoformat(event["created_at"])


def test_edit_work_order_records_updated_event_with_changed_fields(
    client, register, auth_headers
):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker)

    response = client.put(
        f"{WORK_ORDERS}/{order['id']}",
        headers=maker,
        json={
            "title": "秋季飞织跑鞋",
            "quantity": 100,  # 未变化，不应计入本次修改字段
            "workshop": "成型二车间",
            "priority": "normal",  # 未变化
            "assignee": "李师傅",
            "remark": "侧面冲孔，鞋头加固",  # 未变化
            "due_date": "2027-01-15",
        },
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["title"] == "秋季飞织跑鞋"
    assert updated["workshop"] == "成型二车间"
    assert updated["assignee"] == "李师傅"
    assert updated["due_date"] == "2027-01-15"
    assert updated["status"] == order["status"]

    data = _events(client, order["id"], maker)
    assert data["total"] == 2
    event = data["items"][0]
    assert event["action"] == "updated"
    assert event["from_status"] is None
    assert event["to_status"] is None
    assert event["operator_name"] == "maker"
    assert event["detail"].startswith("修改字段：")
    for field in ("title", "workshop", "assignee", "due_date"):
        assert field in event["detail"]
    for field in ("quantity", "priority", "remark", "project_id", "bom_id"):
        assert field not in event["detail"]
    assert data["items"][1]["action"] == "created"


def test_update_can_clear_nullable_fields_and_records_them(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker, due_date="2026-12-31")

    response = client.put(
        f"{WORK_ORDERS}/{order['id']}",
        headers=maker,
        json={"due_date": None},
    )
    assert response.status_code == 200, response.text
    assert response.json()["due_date"] is None

    event = _events(client, order["id"], maker)["items"][0]
    assert event["action"] == "updated"
    assert "due_date" in event["detail"]


def test_status_change_records_status_changed_event(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    admin = tokens["admin"]
    maker_id = client.get("/api/v1/auth/me", headers=maker).json()["id"]
    admin_id = client.get("/api/v1/auth/me", headers=admin).json()["id"]
    order = _create_order(client, maker)

    first = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": "in_progress"},
    )
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "in_progress"

    second = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=admin,
        json={"status": "completed"},
    )
    assert second.status_code == 200, second.text
    assert second.json()["status"] == "completed"

    items = _events(client, order["id"], maker)["items"]
    assert [item["action"] for item in items] == [
        "status_changed",
        "status_changed",
        "created",
    ]

    latest, previous, created = items
    assert latest["from_status"] == "in_progress"
    assert latest["to_status"] == "completed"
    assert latest["operator_id"] == admin_id
    assert latest["operator_name"] == "admin"
    assert latest["detail"] == "状态由「生产中」变更为「已完成」"

    assert previous["from_status"] == "pending"
    assert previous["to_status"] == "in_progress"
    assert previous["operator_id"] == maker_id
    assert previous["operator_name"] == "maker"
    assert previous["detail"] == "状态由「待生产」变更为「生产中」"

    assert created["to_status"] == "pending"


def test_events_are_returned_newest_first_with_actors(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    admin = tokens["admin"]
    order = _create_order(client, maker, status="pending")

    assert client.put(
        f"{WORK_ORDERS}/{order['id']}",
        headers=admin,
        json={"remark": "改为加急生产"},
    ).status_code == 200
    assert client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": "in_progress"},
    ).status_code == 200
    assert client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=admin,
        json={"status": "cancelled"},
    ).status_code == 200

    data = _events(client, order["id"], admin)
    assert data["total"] == 4
    items = data["items"]
    assert [item["action"] for item in items] == [
        "status_changed",
        "status_changed",
        "updated",
        "created",
    ]
    assert [item["operator_name"] for item in items] == [
        "admin",
        "maker",
        "admin",
        "maker",
    ]
    assert [(item["from_status"], item["to_status"]) for item in items] == [
        ("in_progress", "cancelled"),
        ("pending", "in_progress"),
        (None, None),
        (None, "pending"),
    ]
    times = [datetime.fromisoformat(item["created_at"]) for item in items]
    assert times == sorted(times, reverse=True)
    ids = [item["id"] for item in items]
    assert ids == sorted(ids, reverse=True)
    assert items[2]["detail"] == "修改字段：remark（生产说明）"


def test_events_return_404_for_missing_work_order(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)

    for role in ("maker", "admin"):
        response = client.get(
            f"{WORK_ORDERS}/999999/events", headers=tokens[role]
        )
        assert response.status_code == 404
        assert response.json()["detail"] == "工单不存在"


def test_events_endpoint_permissions(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    order = _create_order(client, tokens["maker"])
    url = f"{WORK_ORDERS}/{order['id']}/events"

    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Authorization": "Bearer invalid-token"}).status_code == 401
    assert client.get(url, headers=tokens["designer"]).status_code == 403

    maker_response = client.get(url, headers=tokens["maker"])
    assert maker_response.status_code == 200
    assert maker_response.json()["total"] == 1

    admin_response = client.get(url, headers=tokens["admin"])
    assert admin_response.status_code == 200
    assert admin_response.json()["items"][0]["action"] == "created"


def test_status_update_without_change_skips_event(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker, status="pending")

    response = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": "pending"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "pending"
    assert _events(client, order["id"], maker)["total"] == 1

    # 之后真实的状态变更仍会正常追加事件
    response = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": "in_progress"},
    )
    assert response.status_code == 200, response.text
    items = _events(client, order["id"], maker)["items"]
    assert [item["action"] for item in items] == ["status_changed", "created"]


def test_update_without_actual_field_changes_skips_event(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker)

    # 空请求体与“原样回传全部字段”都不存在实际字段变化
    for payload in (
        {},
        {
            "title": order["title"],
            "quantity": order["quantity"],
            "workshop": order["workshop"],
            "priority": order["priority"],
            "assignee": order["assignee"],
            "remark": order["remark"],
            "due_date": order["due_date"],
            "project_id": None,
            "bom_id": None,
        },
    ):
        response = client.put(
            f"{WORK_ORDERS}/{order['id']}", headers=maker, json=payload
        )
        assert response.status_code == 200, response.text
        assert response.json()["title"] == order["title"]

    data = _events(client, order["id"], maker)
    assert data["total"] == 1
    assert data["items"][0]["action"] == "created"


def test_operator_name_snapshot_uses_display_name_then_username(
    client, register, auth_headers
):
    register("admin", "admin")
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "wang",
            "password": "pass1234",
            "role": "pattern_maker",
            "display_name": "王版师",
        },
    )
    assert response.status_code == 201, response.text
    wang = response.json()
    headers = auth_headers("wang")
    order = _create_order(client, headers, title="审计快照测试")

    first = _events(client, order["id"], headers)["items"][0]
    assert first["operator_id"] == wang["id"]
    assert first["operator_name"] == "王版师"

    # 模拟历史账号 display_name 为空：记录时回退到 username
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == wang["id"]).one()
        user.display_name = ""
        db.commit()
    finally:
        db.close()

    updated = client.put(
        f"{WORK_ORDERS}/{order['id']}", headers=headers, json={"quantity": 260}
    )
    assert updated.status_code == 200, updated.text
    latest = _events(client, order["id"], headers)["items"][0]
    assert latest["action"] == "updated"
    assert latest["operator_name"] == "wang"

    # 之后改名不影响历史事件的姓名快照
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == wang["id"]).one()
        user.display_name = "王师傅改名"
        db.commit()
    finally:
        db.close()
    items = _events(client, order["id"], headers)["items"]
    assert [item["operator_name"] for item in items] == ["wang", "王版师"]


def test_work_order_events_relationship_ordered_and_cascades_on_delete(
    client, register, auth_headers
):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker)
    assert client.put(
        f"{WORK_ORDERS}/{order['id']}", headers=maker, json={"assignee": "赵师傅"}
    ).status_code == 200
    assert client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": "in_progress"},
    ).status_code == 200

    db = SessionLocal()
    try:
        db_order = db.query(WorkOrder).filter(WorkOrder.id == order["id"]).one()
        # 关系按时间正序排列；接口再按时间倒序返回
        assert [event.action for event in db_order.events] == [
            "created",
            "updated",
            "status_changed",
        ]
        db.delete(db_order)
        db.commit()
        remaining = (
            db.query(WorkOrderEvent)
            .filter(WorkOrderEvent.work_order_id == order["id"])
            .count()
        )
        assert remaining == 0
    finally:
        db.close()


def test_existing_work_order_response_and_pdf_unchanged(
    client, register, auth_headers
):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker)
    expected_fields = {
        "id",
        "order_no",
        "title",
        "project_id",
        "bom_id",
        "quantity",
        "workshop",
        "priority",
        "assignee",
        "remark",
        "due_date",
        "status",
        "status_updated_at",
        "created_at",
        "updated_at",
    }
    assert set(order) == expected_fields
    assert "events" not in order

    detail = client.get(f"{WORK_ORDERS}/{order['id']}", headers=maker)
    assert detail.status_code == 200
    assert set(detail.json()) == expected_fields

    listing = client.get(WORK_ORDERS, headers=maker)
    assert listing.status_code == 200
    assert set(listing.json()["items"][0]) == expected_fields

    pdf = client.get(f"{WORK_ORDERS}/{order['id']}/pdf", headers=maker)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["content-disposition"].startswith(
        f"attachment; filename=work_order_{order['id']}.pdf"
    )
    assert pdf.content.startswith(b"%PDF")
    assert len(pdf.content) > 1000


@pytest.mark.parametrize("from_status,to_status", ALLOWED_TRANSITIONS)
def test_allowed_status_transition_succeeds_and_records_event(
    client, register, auth_headers, from_status, to_status
):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker, status=from_status)
    before = client.get(f"{WORK_ORDERS}/{order['id']}", headers=maker).json()

    response = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": to_status},
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["status"] == to_status
    # 合法迁移仍刷新状态更新时间
    assert datetime.fromisoformat(updated["status_updated_at"]) > datetime.fromisoformat(
        before["status_updated_at"]
    )

    data = _events(client, order["id"], maker)
    assert data["total"] == 2
    latest, created = data["items"]
    assert latest["action"] == "status_changed"
    assert latest["from_status"] == from_status
    assert latest["to_status"] == to_status
    assert latest["detail"] == (
        f"状态由「{STATUS_LABELS[from_status]}」变更为「{STATUS_LABELS[to_status]}」"
    )
    assert created["action"] == "created"
    assert created["to_status"] == from_status


@pytest.mark.parametrize("from_status,to_status", ILLEGAL_TRANSITIONS)
def test_illegal_status_transition_returns_409_without_side_effects(
    client, register, auth_headers, from_status, to_status
):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker, status=from_status)
    before = client.get(f"{WORK_ORDERS}/{order['id']}", headers=maker).json()

    response = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": to_status},
    )
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == (
        f"工单状态不能从「{STATUS_LABELS[from_status]}」"
        f"变更为「{STATUS_LABELS[to_status]}」"
    )

    # 工单状态、时间戳与事件数量均不得被非法请求改动
    after = client.get(f"{WORK_ORDERS}/{order['id']}", headers=maker).json()
    assert after["status"] == from_status
    assert after["status_updated_at"] == before["status_updated_at"]
    assert after["updated_at"] == before["updated_at"]
    assert _events(client, order["id"], maker)["total"] == 1

    db = SessionLocal()
    try:
        db_order = db.query(WorkOrder).filter(WorkOrder.id == order["id"]).one()
        assert db_order.status == from_status
        assert db_order.status_updated_at == datetime.fromisoformat(
            before["status_updated_at"]
        )
        assert (
            db.query(WorkOrderEvent)
            .filter(WorkOrderEvent.work_order_id == order["id"])
            .count()
        ) == 1
    finally:
        db.close()

    # 拦截后合法迁移仍可正常进行，避免残留事务影响后续请求
    follow_up_target = {"pending": "cancelled", "in_progress": "cancelled", "cancelled": "pending"}
    if from_status in follow_up_target:
        follow_up = client.patch(
            f"{WORK_ORDERS}/{order['id']}/status",
            headers=maker,
            json={"status": follow_up_target[from_status]},
        )
        assert follow_up.status_code == 200, follow_up.text


@pytest.mark.parametrize("status", ["pending", "in_progress", "completed", "cancelled"])
def test_same_status_update_is_idempotent(client, register, auth_headers, status):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker, status=status)
    before = client.get(f"{WORK_ORDERS}/{order['id']}", headers=maker).json()

    response = client.patch(
        f"{WORK_ORDERS}/{order['id']}/status",
        headers=maker,
        json={"status": status},
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["status"] == status
    assert datetime.fromisoformat(updated["status_updated_at"]) > datetime.fromisoformat(
        before["status_updated_at"]
    )

    data = _events(client, order["id"], maker)
    assert data["total"] == 1
    assert data["items"][0]["action"] == "created"

# ---------------- 工艺 PDF ----------------

CRAFT_PIECES = [
    {
        "id": 1,
        "name": "鞋头片",
        "material": "超纤网布",
        "area_mm2": 1280.5,
        "area_m2": 0.0012805,
        "perimeter_mm": 142.3,
    },
    {
        "id": 2,
        "name": "后跟片",
        "material": "热熔胶膜",
        "area_mm2": 860.25,
        "area_m2": 0.0008603,
        "perimeter_mm": 118.6,
    },
]

BOM_PIECES = [
    {
        "name": "鞋头片",
        "material": "面料",
        "area_mm2": 1280.5,
        "area_m2": 0.0013,
        "perimeter_mm": 142.3,
    },
    {
        "name": "后跟片",
        "material": "面料",
        "area_mm2": 860.25,
        "area_m2": 0.0009,
        "perimeter_mm": 118.6,
    },
]


def _craft_result(pieces=None):
    """构造项目 craft_result JSON 文本。"""
    return json.dumps(
        {
            "craft_text": "鞋头片位于前掌区域，需沿轮廓车线加固。\n后跟片采用热熔胶膜复合。",
            "pieces": pieces if pieces is not None else CRAFT_PIECES,
            "summary": {"piece_count": 2, "stitch_count": 34, "hole_count": 8},
        },
        ensure_ascii=False,
    )


def _seed_project_and_bom(craft_result=None, bom_pieces=None):
    """在测试库中预置项目与 BOM 记录，返回 (project_id, bom_id)。"""
    db = SessionLocal()
    try:
        project = Project(
            name="春季网布跑鞋项目",
            description="工艺 PDF 测试项目",
            craft_result=_craft_result() if craft_result is None else craft_result,
        )
        db.add(project)
        db.flush()

        bom = BomRecord(
            project_id=project.id,
            piece_count=2,
            net_area_m2=0.0321,
            gross_area_m2=0.0347,
            fabric_length_m=0.0248,
            total_cost=36.5,
            pieces_json=json.dumps(
                BOM_PIECES if bom_pieces is None else bom_pieces, ensure_ascii=False
            ),
            summary_text="测试核算说明",
        )
        db.add(bom)
        db.flush()

        db.add_all([
            BomItem(
                bom_id=bom.id,
                category="面料",
                name="超纤网布",
                spec="1.4m 门幅",
                quantity=0.0248,
                unit="米",
                amount=12.4,
                remark="主面料",
            ),
            BomItem(
                bom_id=bom.id,
                category="辅料",
                name="鞋带",
                spec="120cm 圆形",
                quantity=2,
                unit="个",
                amount=3.2,
                remark="",
            ),
        ])
        db.commit()
        return project.id, bom.id
    finally:
        db.close()


def _assert_pdf_response(response, order_id):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    disposition = response.headers["content-disposition"]
    assert disposition.startswith(
        f"attachment; filename=process_sheet_{order_id}.pdf"
    )
    # 中文文件名按 RFC 5987 编码，保留 UTF-8 前缀
    assert "filename*=UTF-8''" in disposition
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 1000


def test_process_pdf_without_project_and_bom(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    order = _create_order(client, maker)

    response = client.get(f"{WORK_ORDERS}/{order['id']}/process-pdf", headers=maker)
    _assert_pdf_response(response, order["id"])


def test_process_pdf_with_project_craft_and_bom(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    project_id, bom_id = _seed_project_and_bom()
    order = _create_order(client, maker, project_id=project_id, bom_id=bom_id)

    response = client.get(f"{WORK_ORDERS}/{order['id']}/process-pdf", headers=maker)
    _assert_pdf_response(response, order["id"])


def test_process_pdf_falls_back_to_bom_pieces_without_craft(
    client, register, auth_headers
):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    project_id, bom_id = _seed_project_and_bom(craft_result="")
    order = _create_order(client, maker, project_id=project_id, bom_id=bom_id)

    response = client.get(f"{WORK_ORDERS}/{order['id']}/process-pdf", headers=maker)
    _assert_pdf_response(response, order["id"])


def test_process_pdf_tolerates_invalid_craft_json(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    project_id, bom_id = _seed_project_and_bom(craft_result="{not-a-json")
    order = _create_order(client, maker, project_id=project_id, bom_id=bom_id)

    response = client.get(f"{WORK_ORDERS}/{order['id']}/process-pdf", headers=maker)
    _assert_pdf_response(response, order["id"])


def test_process_pdf_paginates_long_piece_table(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    maker = tokens["maker"]
    long_pieces = [
        {
            "name": f"裁片 {index}",
            "material": "复合面料",
            "area_mm2": 1000 + index,
            "area_m2": 0.001 + index / 1_000_000,
            "perimeter_mm": 100 + index,
        }
        for index in range(1, 61)
    ]
    project_id, bom_id = _seed_project_and_bom(
        craft_result=_craft_result(pieces=long_pieces), bom_pieces=long_pieces
    )
    order = _create_order(client, maker, project_id=project_id, bom_id=bom_id)

    response = client.get(f"{WORK_ORDERS}/{order['id']}/process-pdf", headers=maker)
    _assert_pdf_response(response, order["id"])

    # 长表格自动分页：页数应大于 1
    page_counts = [int(value) for value in re.findall(rb"/Count (\d+)", response.content)]
    assert page_counts and max(page_counts) > 1


def test_process_pdf_permissions_and_missing_order(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    order = _create_order(client, tokens["maker"])
    url = f"{WORK_ORDERS}/{order['id']}/process-pdf"

    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Authorization": "Bearer invalid-token"}).status_code == 401
    assert client.get(url, headers=tokens["designer"]).status_code == 403

    missing = client.get(f"{WORK_ORDERS}/999999/process-pdf", headers=tokens["maker"])
    assert missing.status_code == 404
    assert missing.json()["detail"] == "工单不存在"

    assert client.get(url, headers=tokens["maker"]).status_code == 200
    assert client.get(url, headers=tokens["admin"]).status_code == 200
