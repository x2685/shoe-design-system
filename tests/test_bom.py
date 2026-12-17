"""BOM 服务端 CSV 导出、历史记录删除与角色权限测试。"""
import csv
import io
import re
from datetime import datetime


SPECIAL_PIECE = '前帮"左",\n裁片'
SPECIAL_MATERIAL = '超纤"面料",\nA'


def _tokens(register, auth_headers):
    register("admin", "admin")
    register("designer", "designer")
    register("maker", "pattern_maker")
    return {
        "admin": auth_headers("admin"),
        "designer": auth_headers("designer"),
        "maker": auth_headers("maker"),
    }


def _create_bom(client, headers):
    """通过真实核算接口创建一条 BOM：含逗号、引号、换行的名称用于验证 CSV 转义。"""
    response = client.post(
        "/api/v1/bom/calculate",
        headers=headers,
        json={
            "pieces": [
                {
                    "name": SPECIAL_PIECE,
                    "material": SPECIAL_MATERIAL,
                    "polygon": [[0, 0], [1000, 0], [1000, 500], [0, 500]],
                },
                {
                    "name": "后帮",
                    "material": "里布",
                    "polygon": [[0, 0], [400, 0], [400, 300], [0, 300]],
                },
            ],
            "coordinate_type": "pixel",
            "mm_per_pixel": 0.2,
            "loss_rate": 0.08,
            "fabric_width_mm": 1400,
            "fabric_utilization": 0.85,
            "include_accessories": True,
            "stitch_length_mm": 1200,
            "hole_count": 12,
            "fabric_price_per_m": 250000,
            "thread_price_per_m": 0.03,
            "hole_price_per_piece": 0.15,
            "glue_price_per_kg": 18.0,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _parse_csv(content: bytes):
    text = content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text)))


def _number_text(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def test_bom_csv_export_content_and_escaping(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    headers = tokens["maker"]
    bom = _create_bom(client, headers)
    bom_id = bom["bom_id"]

    before = datetime.now()
    response = client.get(f"/api/v1/bom/{bom_id}/csv", headers=headers)
    after = datetime.now()

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].lower() == "text/csv; charset=utf-8"
    disposition = response.headers["content-disposition"]
    match = re.fullmatch(r'attachment; filename="BOM_(\d+)_(\d{8})\.csv"', disposition)
    assert match, disposition
    assert int(match.group(1)) == bom_id
    assert match.group(2) in {before.strftime("%Y%m%d"), after.strftime("%Y%m%d")}

    # 正文以 UTF-8 BOM 开头，可被 Excel / WPS 直接识别中文
    assert response.content.startswith(b"\xef\xbb\xbf")
    assert response.content[3:].decode("utf-8").startswith('"鞋绘智搭 BOM 物料清单"')

    rows = _parse_csv(response.content)
    assert rows[0] == ["鞋绘智搭 BOM 物料清单"]
    assert rows[1][0:2] == ["BOM 编号", str(bom_id)]
    assert rows[1][2] == "核算时间"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", rows[1][3])
    assert rows[2] == ["裁片数量", str(bom["piece_count"]), "损耗系数", "8.0%"]
    assert rows[3] == [
        "净面积(m²)",
        f"{bom['net_area_m2']:,.4f}",
        "含损耗面积(m²)",
        f"{bom['gross_area_m2']:,.4f}",
    ]
    assert rows[4] == [
        "面料用量(m)",
        f"{bom['fabric_length_m']:,.3f}",
        "预估金额",
        f"{bom['total_cost']:,.2f}",
    ]
    assert rows[5] == []
    assert rows[6] == ["类别", "名称", "规格", "用量", "单位", "单价", "金额", "备注"]

    item_rows = []
    index = 7
    while index < len(rows) and rows[index]:
        item_rows.append(rows[index])
        index += 1
    assert rows[index] == []
    assert rows[index + 1] == ["裁片", "物料", "面积(mm²)", "面积(m²)", "周长(mm)"]
    piece_rows = rows[index + 2 :]

    assert len(item_rows) == len(bom["items"])
    for row, item in zip(item_rows, bom["items"]):
        # 含逗号 / 引号 / 换行的字段仍是一个单元格
        assert len(row) == 8
        assert row == [
            item["category"],
            item["name"],
            item["spec"],
            _number_text(item["quantity"]),
            item["unit"],
            _number_text(item["unit_price"]),
            _number_text(item["amount"]),
            item["remark"],
        ]
    special_row = item_rows[0]
    assert special_row[1] == SPECIAL_MATERIAL
    assert SPECIAL_PIECE in special_row[7]

    assert len(piece_rows) == len(bom["pieces"]) == 2
    for row, piece in zip(piece_rows, bom["pieces"]):
        assert len(row) == 5
        assert row == [
            piece["name"],
            piece["material"],
            _number_text(piece["area_mm2"]),
            _number_text(piece["area_m2"]),
            _number_text(piece["perimeter_mm"]),
        ]
    assert piece_rows[0][0] == SPECIAL_PIECE
    assert piece_rows[0][1] == SPECIAL_MATERIAL


def test_bom_csv_export_not_found(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    response = client.get("/api/v1/bom/999999/csv", headers=tokens["admin"])
    assert response.status_code == 404
    assert response.json()["detail"] == "BOM 记录不存在"


def test_designer_cannot_export_or_delete_bom(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    bom = _create_bom(client, tokens["admin"])
    bom_id = bom["bom_id"]

    assert client.get(f"/api/v1/bom/{bom_id}/csv", headers=tokens["designer"]).status_code == 403
    assert client.delete(f"/api/v1/bom/{bom_id}", headers=tokens["designer"]).status_code == 403

    # 设计师的删除请求不得生效
    detail = client.get(f"/api/v1/bom/{bom_id}", headers=tokens["maker"])
    assert detail.status_code == 200
    assert detail.json()["bom_id"] == bom_id


def test_delete_bom_record_and_csv_after_delete(client, register, auth_headers):
    tokens = _tokens(register, auth_headers)
    headers = tokens["maker"]
    bom = _create_bom(client, headers)
    bom_id = bom["bom_id"]

    # 未登录不可访问
    assert client.get(f"/api/v1/bom/{bom_id}/csv").status_code == 401
    assert client.delete(f"/api/v1/bom/{bom_id}").status_code == 401

    response = client.delete(f"/api/v1/bom/{bom_id}", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json() == {"message": "BOM 记录已删除", "bom_id": bom_id}

    assert client.get(f"/api/v1/bom/{bom_id}", headers=headers).status_code == 404
    assert client.get(f"/api/v1/bom/{bom_id}/csv", headers=headers).status_code == 404
    assert client.delete(f"/api/v1/bom/{bom_id}", headers=headers).status_code == 404
    listing = client.get("/api/v1/bom", headers=headers).json()
    assert listing["total"] == 0
