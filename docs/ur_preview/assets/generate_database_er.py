from __future__ import annotations

import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SQL_PATH = ROOT / "sql" / "new_system_baseline.sql"
DOC_PATH = ROOT / "docs" / "数据库现状梳理与检查表.md"
OUT_HTML = HERE.parent / "database_er_diagrams.html"
MANIFEST_PATH = HERE / "database_er_manifest.json"
TABLE_NAMES_JS_PATH = HERE / "database_er_table_names.js"

GROUPS = [
    {
        "id": "01_organization",
        "title": "组织、名单与用户属性图",
        "description": "组织树、预录身份名单与登录账号的归属关系。",
        "tables": ["sys_department", "sys_person_roster", "sys_user"],
    },
    {
        "id": "02_rbac",
        "title": "角色、权限、菜单与数据范围属性图",
        "description": "角色权限集合、动态菜单及管理员数据范围授权。",
        "tables": [
            "sys_role",
            "sys_permission",
            "sys_menu",
            "sys_user_role",
            "sys_role_permission",
            "sys_role_menu",
            "sys_user_data_scope",
        ],
    },
    {
        "id": "03_space",
        "title": "场地与维修窗口属性图",
        "description": "场地主档、每日开放规则及不可预约的维修时段。",
        "tables": ["lab", "lab_maintenance_window"],
    },
    {
        "id": "04_document",
        "title": "共享单据、审批、策略与日志属性图",
        "description": "统一单据身份、审批待办、过程事件、业务策略与操作审计。",
        "tables": ["business_policy", "biz_document", "approval_task", "document_event", "sys_operation_log"],
    },
    {
        "id": "05_booking",
        "title": "场地预约属性图",
        "description": "预约资格限制、节次、周期规则、单次预约与场地占用。",
        "tables": ["user_booking_restriction", "class_period", "lab_booking_series", "lab_booking", "lab_slot"],
    },
    {
        "id": "06_material_location",
        "title": "物料、固定资产与库位属性图",
        "description": "统一物料档案、单台资产、库位负责人及其变动历史。",
        "tables": ["material", "fixed_asset", "stock_location", "stock_location_admin", "stock_location_responsible_history"],
    },
    {
        "id": "07_stock_plan",
        "title": "库存余额与预设方案属性图",
        "description": "耗材库位余额、乐观锁及教师个人物料预设方案。",
        "tables": ["stock_balance", "material_booking_plan", "material_booking_plan_line"],
    },
    {
        "id": "08_claim_main",
        "title": "助理授权与物料申领主档属性图",
        "description": "教师限时助理授权、ROOT/CHILD 申领结构及审核关闭信息。",
        "tables": ["material_assistant_grant", "material_claim"],
    },
    {
        "id": "09_claim_detail",
        "title": "申领节次、明细、分配与预占属性图",
        "description": "申领版本、非连续节次段、计划库位分配及分时段预占。",
        "tables": ["material_claim_segment", "material_claim_line", "material_claim_allocation", "material_reservation"],
    },
    {
        "id": "10_stock_business",
        "title": "库存单据、核销、流水与通知属性图",
        "description": "库存业务主行、来源关系、核销明细、不可变流水及业务通知。",
        "tables": ["material_document", "material_document_line", "material_settlement", "stock_movement", "material_notification"],
    },
    {
        "id": "11_purchase_analysis",
        "title": "进货推荐分析属性图",
        "description": "推荐分析批次、耗材计算快照及推荐处理结果。",
        "tables": ["purchase_analysis_run", "purchase_recommendation"],
    },
    {
        "id": "12_purchase_list",
        "title": "共享进货清单属性图",
        "description": "全校共享进货计划、物料行、来源及归档控制。",
        "tables": ["purchase_list", "purchase_list_line"],
    },
]

OVERVIEW_GROUPS = {
    "A_用户_RBAC_策略_日志": [
        "sys_department", "sys_person_roster", "sys_user", "sys_role", "sys_permission", "sys_menu",
        "sys_user_role", "sys_role_permission", "sys_role_menu", "sys_user_data_scope", "business_policy", "sys_operation_log",
    ],
    "B_场地与共享单据": ["lab", "lab_maintenance_window", "biz_document", "approval_task", "document_event"],
    "C_场地预约": ["user_booking_restriction", "class_period", "lab_booking_series", "lab_booking", "lab_slot"],
    "D_物料与库位": [
        "material", "fixed_asset", "stock_location", "stock_location_admin", "stock_location_responsible_history",
        "stock_balance", "material_booking_plan", "material_booking_plan_line", "material_assistant_grant",
    ],
    "E_申领与库存业务": [
        "material_claim", "material_claim_segment", "material_claim_line", "material_claim_allocation", "material_reservation",
        "material_document", "material_document_line", "material_settlement", "stock_movement", "material_notification",
    ],
    "F_进货推荐与清单": ["purchase_analysis_run", "purchase_recommendation", "purchase_list", "purchase_list_line"],
}

OVERVIEW_EDGES = [
    ("SYS_DEPARTMENT", "SYS_PERSON_ROSTER"), ("SYS_DEPARTMENT", "SYS_USER"), ("SYS_PERSON_ROSTER", "SYS_USER"),
    ("SYS_USER", "SYS_USER_ROLE"), ("SYS_ROLE", "SYS_USER_ROLE"),
    ("SYS_ROLE", "SYS_ROLE_PERMISSION"), ("SYS_PERMISSION", "SYS_ROLE_PERMISSION"),
    ("SYS_ROLE", "SYS_ROLE_MENU"), ("SYS_MENU", "SYS_ROLE_MENU"), ("SYS_PERMISSION", "SYS_MENU"),
    ("SYS_USER", "SYS_USER_DATA_SCOPE"), ("SYS_DEPARTMENT", "SYS_USER_DATA_SCOPE"),
    ("BUSINESS_POLICY", "BIZ_DOCUMENT"), ("BIZ_DOCUMENT", "APPROVAL_TASK"),
    ("BIZ_DOCUMENT", "DOCUMENT_EVENT"), ("APPROVAL_TASK", "DOCUMENT_EVENT"), ("BIZ_DOCUMENT", "SYS_OPERATION_LOG"),
    ("LAB", "LAB_MAINTENANCE_WINDOW"), ("LAB", "LAB_BOOKING_SERIES"), ("LAB", "LAB_BOOKING"),
    ("CLASS_PERIOD", "LAB_BOOKING_SERIES"), ("CLASS_PERIOD", "LAB_BOOKING"),
    ("LAB_BOOKING_SERIES", "LAB_BOOKING"), ("LAB_BOOKING", "LAB_SLOT"),
    ("SYS_USER", "USER_BOOKING_RESTRICTION"), ("BIZ_DOCUMENT", "USER_BOOKING_RESTRICTION"),
    ("BIZ_DOCUMENT", "LAB_BOOKING_SERIES"), ("BIZ_DOCUMENT", "LAB_BOOKING"),
    ("MATERIAL", "FIXED_ASSET"), ("STOCK_LOCATION", "FIXED_ASSET"),
    ("STOCK_LOCATION", "STOCK_LOCATION_ADMIN"), ("STOCK_LOCATION", "STOCK_LOCATION_RESPONSIBLE_HISTORY"),
    ("MATERIAL", "STOCK_BALANCE"), ("STOCK_LOCATION", "STOCK_BALANCE"),
    ("MATERIAL_BOOKING_PLAN", "MATERIAL_BOOKING_PLAN_LINE"), ("MATERIAL", "MATERIAL_BOOKING_PLAN_LINE"),
    ("MATERIAL_ASSISTANT_GRANT", "MATERIAL_CLAIM"), ("MATERIAL_CLAIM", "MATERIAL_CLAIM"),
    ("MATERIAL_CLAIM", "MATERIAL_CLAIM_SEGMENT"), ("MATERIAL_CLAIM", "MATERIAL_CLAIM_LINE"),
    ("MATERIAL_CLAIM_LINE", "MATERIAL_CLAIM_ALLOCATION"), ("MATERIAL_CLAIM_ALLOCATION", "MATERIAL_RESERVATION"),
    ("MATERIAL_CLAIM_SEGMENT", "MATERIAL_RESERVATION"), ("BIZ_DOCUMENT", "MATERIAL_CLAIM"),
    ("BIZ_DOCUMENT", "MATERIAL_DOCUMENT"), ("MATERIAL_CLAIM", "MATERIAL_DOCUMENT"),
    ("MATERIAL_DOCUMENT", "MATERIAL_DOCUMENT_LINE"), ("MATERIAL_DOCUMENT", "MATERIAL_SETTLEMENT"),
    ("MATERIAL_DOCUMENT_LINE", "MATERIAL_SETTLEMENT"), ("MATERIAL_DOCUMENT", "STOCK_MOVEMENT"),
    ("MATERIAL_DOCUMENT_LINE", "STOCK_MOVEMENT"), ("MATERIAL_DOCUMENT", "MATERIAL_NOTIFICATION"),
    ("MATERIAL_CLAIM", "MATERIAL_NOTIFICATION"),
    ("PURCHASE_ANALYSIS_RUN", "PURCHASE_RECOMMENDATION"), ("MATERIAL", "PURCHASE_RECOMMENDATION"),
    ("PURCHASE_LIST", "PURCHASE_LIST_LINE"), ("MATERIAL", "PURCHASE_LIST_LINE"),
    ("PURCHASE_LIST_LINE", "PURCHASE_RECOMMENDATION"),
]

LOGICAL_RELATIONS = [
    ("lab_booking_series", "series_id", "lab_booking", "周期展开"),
    ("class_period", "start_period_id", "lab_booking", "开始节次"),
    ("class_period", "end_period_id", "lab_booking", "结束节次"),
    ("biz_document", "document_id", "sys_operation_log", "审计关联"),
    ("biz_document", "document_no", "lab_booking", "LAB+预约ID"),
    ("biz_document", "document_no", "lab_booking_series", "LBS+规则ID"),
]

FIELD_LABELS = {
    "parent_id": "层级关系", "department_id": "归属部门", "roster_id": "身份名单", "user_id": "用户",
    "role_id": "角色", "permission_id": "权限", "menu_id": "菜单", "document_id": "共享单据",
    "task_id": "审批任务", "lab_id": "场地", "booking_id": "来源预约", "series_id": "周期展开",
    "start_period_id": "开始节次", "end_period_id": "结束节次", "material_id": "物料", "location_id": "库位",
    "plan_id": "预设方案", "teacher_id": "教师", "student_id": "学生", "delegate_grant_id": "授权快照",
    "parent_claim_id": "父子拆分", "claim_id": "申领", "claim_line_id": "申领行", "allocation_id": "计划分配",
    "claim_segment_id": "节次段", "fixed_asset_id": "单台资产", "biz_document_id": "共享单据",
    "business_chain_id": "申领业务链", "source_material_document_id": "来源单据", "material_document_id": "库存单据",
    "source_material_document_line_id": "来源单据行", "run_id": "分析批次", "accepted_line_id": "接受清单行",
    "purchase_list_id": "所属清单", "closed_by": "归档人", "operator_id": "经办人", "recipient_user_id": "接收人",
    "decision_by": "处理人", "revoked_by": "撤销人", "source_document_id": "来源单据", "policy_id": "业务策略",
}


def parse_sql():
    sql = SQL_PATH.read_text(encoding="utf-8")
    tables = {}
    pattern = re.compile(r"CREATE TABLE(?: IF NOT EXISTS)?\s+\x60?([a-z][a-z0-9_]*)\x60?\s*\((.*?)\) ENGINE=InnoDB", re.S)
    for match in pattern.finditer(sql):
        name, body = match.group(1), match.group(2)
        fields = []
        for line in body.splitlines():
            field = re.match(
                r"\s*\x60?([a-z][a-z0-9_]*)\x60?\s+(BIGINT|VARCHAR(?:\(\d+\))?|DECIMAL(?:\(\d+,\d+\))?|DATETIME(?:\(3\))?|INT|TINYINT|TEXT|JSON|DATE|TIME)\b",
                line,
                re.I,
            )
            if field:
                fields.append({"name": field.group(1), "type": field.group(2).upper()})
        fkeys = []
        for fk in re.finditer(
            r"FOREIGN KEY\s*\(\s*\x60?([a-z][a-z0-9_]*)\x60?\s*\)\s+REFERENCES\s+\x60?([a-z][a-z0-9_]*)\x60?\s*\(",
            body,
            re.I,
        ):
            fkeys.append({"field": fk.group(1), "parent": fk.group(2)})
        unique_single = set()
        for uk in re.finditer(r"UNIQUE KEY\s+\x60?[a-zA-Z0-9_]+\x60?\s*\(\s*\x60?([a-z][a-z0-9_]*)\x60?\s*\)", body, re.I):
            unique_single.add(uk.group(1))
        tables[name] = {"fields": fields, "fkeys": fkeys, "unique_single": unique_single}
    return tables


def parse_doc():
    doc = DOC_PATH.read_text(encoding="utf-8")
    result = {}
    pattern = re.compile(r"^## \d+\. \x60([a-z][a-z0-9_]*)\x60：([^\n]+)\n(.*?)(?=^## \d+\. \x60|^---$|\Z)", re.M | re.S)
    for match in pattern.finditer(doc):
        table, title, body = match.group(1), match.group(2).strip(), match.group(3)
        purpose_match = re.search(r"\*\*用途\*\*：([^\n]+)", body)
        purpose = purpose_match.group(1).strip() if purpose_match else title
        fields = {}
        for field in re.finditer(r"^\| \x60([a-z][a-z0-9_]*)\x60 \| ([^|]+) \| ([^|]+) \|", body, re.M):
            fields[field.group(1)] = field.group(3).strip()
        result[table] = {"title": title, "purpose": purpose, "fields": fields}
    return result


def plain_text(value: str) -> str:
    value = value.replace("**", "").replace("`", "")
    value = re.sub(r"\s+", " ", value).strip()
    return value


def mermaid_comment(value: str) -> str:
    value = plain_text(value)
    value = value.split("；", 1)[0]
    value = value.replace('"', "").replace("\\", "")
    value = value.replace("{", "（").replace("}", "）")
    if len(value) > 36:
        value = value[:35].rstrip() + "…"
    return value or "见中文检查表"


def base_type(value: str) -> str:
    return re.sub(r"\(.*", "", value).upper()


def relation_label(field: str) -> str:
    return FIELD_LABELS.get(field, "关联")


def build_detail_diagram(group, tables):
    names = set(group["tables"])
    lines = ["erDiagram"]
    relations = []
    for child in group["tables"]:
        for fk in tables[child]["fkeys"]:
            parent = fk["parent"]
            if parent not in names:
                continue
            cardinality = "||--o|" if fk["field"] in tables[child]["unique_single"] else "||--o{"
            relations.append((parent, child, fk["field"], cardinality))
    for parent, field, child, label in LOGICAL_RELATIONS:
        if parent in names and child in names:
            cardinality = "||--o|" if field in tables[child]["unique_single"] else "||--o{"
            relations.append((parent, child, field, cardinality, label))
    seen = set()
    for relation in relations:
        parent, child, field, cardinality = relation[:4]
        label = relation[4] if len(relation) == 5 else relation_label(field)
        key = (parent, child, field)
        if key in seen:
            continue
        seen.add(key)
        lines.append(f'    {parent.upper()} {cardinality} {child.upper()} : "{label}"')
    for table_name in group["tables"]:
        table = tables[table_name]
        lines.append(f"    {table_name.upper()} {{")
        fk_names = {fk["field"] for fk in table["fkeys"]}
        for field in table["fields"]:
            field_name = field["name"]
            if field_name == "id":
                key = "PK"
            elif field_name in fk_names:
                key = "FK"
            elif field_name in table["unique_single"]:
                key = "UK"
            else:
                key = ""
            comment = mermaid_comment(DOCS[table_name]["fields"].get(field_name, field_name))
            key_part = f" {key}" if key else ""
            lines.append(f'        {base_type(field["type"])} {field_name}{key_part} "{comment}"')
        lines.append("    }")
    return "\n".join(lines)


def build_overview():
    panel_width = 1100
    chip_width = 340
    row_gap = 30
    start_y = 30
    positions = [(40, start_y), (1180, start_y)]
    groups = list(OVERVIEW_GROUPS.items())
    rows = [groups[index:index + 2] for index in range(0, len(groups), 2)]
    svg = []
    y = start_y
    for row in rows:
        heights = [90 + ((len(tables) + 2) // 3) * 60 for _, tables in row]
        row_height = max(heights)
        for (group_name, table_names), (x, _), panel_height in zip(row, positions, heights):
            title = group_name.replace("_", " / ")
            svg.append(f'<rect x="{x}" y="{y}" width="{panel_width}" height="{panel_height}" rx="16" fill="var(--bg2)" stroke="var(--rule)"/>')
            svg.append(f'<text x="{x + 20}" y="{y + 32}" fill="var(--ink)" font-size="20" font-weight="700">{html.escape(title)}</text>')
            for index, table_name in enumerate(table_names):
                column = index % 3
                line = index // 3
                chip_x = x + 20 + column * 360
                chip_y = y + 52 + line * 60
                svg.append(f'<rect x="{chip_x}" y="{chip_y}" width="{chip_width}" height="52" rx="7" fill="var(--surface)" stroke="var(--rule)"/>')
                svg.append(f'<text x="{chip_x + 12}" y="{chip_y + 20}" fill="var(--ink)" font-size="14" font-family="var(--font-mono)">{table_name}</text>')
                svg.append(f'<text x="{chip_x + 12}" y="{chip_y + 42}" fill="var(--muted)" font-size="13">{html.escape(DOCS[table_name]["title"])}</text>')
        y += row_height + row_gap
    flow = [
        "用户 / 角色 / 数据范围  →  场地预约、物料申领与库存操作",
        "共享单据  →  审批任务  →  过程事件；操作日志独立留痕",
        "场地  →  周期 / 单次预约  →  占用槽；维修窗口参与冲突校验",
        "物料 / 库位  →  申领分配  →  预占  →  库存单据  →  核销 / 流水 / 通知",
        "实发 / 归还 / 核销 + 库存 / 预占  →  进货推荐  →  共享进货清单",
    ]
    flow_height = 58 + len(flow) * 36
    svg.append(f'<rect x="40" y="{y}" width="2240" height="{flow_height}" rx="16" fill="var(--note)" stroke="var(--rule)"/>')
    svg.append(f'<text x="64" y="{y + 36}" fill="var(--ink)" font-size="20" font-weight="700">主要跨模块关系</text>')
    for index, text in enumerate(flow):
        svg.append(f'<text x="64" y="{y + 72 + index * 36}" fill="var(--muted)" font-size="18">{html.escape(text)}</text>')
    height = y + flow_height + 30
    return f'<svg class="overview_svg" xmlns="http://www.w3.org/2000/svg" width="2320" height="{height}" viewBox="0 0 2320 {height}" role="img" aria-label="45 表关系总览">' + "".join(svg) + "</svg>"


def figure_footer(group):
    purposes = []
    for table_name in group["tables"]:
        purposes.append(f"<li><code>{html.escape(table_name)}</code>：{html.escape(plain_text(DOCS[table_name]['purpose']))}</li>")
    return '<details class="table_notes"><summary>查看本图表的用途说明</summary><ul>' + "".join(purposes) + "</ul></details>"


TABLES = parse_sql()
DOCS = parse_doc()
assert len(TABLES) == 45, f"基线表数量异常：{len(TABLES)}"
assert len(DOCS) == 45, f"检查表表数量异常：{len(DOCS)}"
assert set(TABLES) == set(DOCS), "基线与检查表的表名集合不一致"
assert sum(len(table["fields"]) for table in TABLES.values()) == 691, "基线字段总数不是 691"

covered = [name for group in GROUPS for name in group["tables"]]
assert len(covered) == 45 and len(set(covered)) == 45, "明细图分组存在遗漏或重复"
assert set(covered) == set(TABLES), "明细图未完整覆盖 45 表"

figures = [{
    "id": "00_overview",
    "title": "45 表关系总览",
    "description": "按业务分组展示全部表名及主要关联；字段明细见后续 12 张图。",
    "tables": list(TABLES),
    "field_count": 0,
    "diagram": build_overview(),
}]
for group in GROUPS:
    figures.append({
        "id": group["id"],
        "title": group["title"],
        "description": group["description"],
        "tables": group["tables"],
        "field_count": sum(len(TABLES[name]["fields"]) for name in group["tables"]),
        "diagram": build_detail_diagram(group, TABLES),
    })

figure_html = []
total = len(figures)
for index, figure in enumerate(figures, 1):
    number = f"{index:02d} / {total:02d}"
    png_name = f"database_er_{figure['id']}.png"
    figure["png"] = png_name
    table_count = len(figure["tables"])
    if figure["id"] == "00_overview":
        note = "总览仅展示主要关系，不代表全部外键；明细图完整展开 691 个字段，预留及遗留字段仍按检查表保留。"
        notes = ""
    else:
        note = f"本图覆盖 {table_count} 张表、{figure['field_count']} 个字段；PK=主键、FK=外键、UK=唯一。外部关联及跨模块关系见总览图。"
        notes = figure_footer(GROUPS[index - 2])
    canvas_content = figure["diagram"] if figure["id"] == "00_overview" else f'<pre class="mermaid">{html.escape(figure["diagram"])}</pre>'
    figure_html.append(f"""
      <figure class="diagram" id="{figure['id']}" data-figure-id="{figure['id']}" data-table-count="{table_count}" data-field-count="{figure['field_count']}">
        <figcaption>
          <span class="figure_number">{number}</span>
          <div class="figure_heading"><h2>{html.escape(figure['title'])}</h2><p>{html.escape(figure['description'])}</p></div>
          <a class="png_link" href="assets/{png_name}" download>PNG</a>
        </figcaption>
        <div class="diagram_canvas">{canvas_content}</div>
        <p class="attribute_note"><strong>属性说明：</strong>{html.escape(note)}</p>
        {notes}
      </figure>""")

nav_html = "".join(f'<a href="#{figure["id"]}">{html.escape(figure["title"])}</a>' for figure in figures)
manifest = {
    "title": "实验室管理系统数据库 ER 图",
    "figure_count": len(figures),
    "table_count": len(TABLES),
    "field_count": sum(len(table["fields"]) for table in TABLES.values()),
    "figures": [{k: v for k, v in figure.items() if k != "diagram"} for figure in figures],
}

css = r"""
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    html { scroll-behavior: smooth; }
    body { min-height: 100vh; padding: 24px; background: var(--bg); color: var(--ink); font-family: var(--font); font-size: 15px; line-height: 1.65; }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .page { max-width: var(--max); margin: 0 auto; }
    .topbar { position: sticky; top: 14px; z-index: 20; display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 12px 16px; border: 1px solid var(--rule); border-radius: 14px; background: var(--glass); backdrop-filter: blur(12px); }
    .brand { display: flex; align-items: center; gap: 10px; color: var(--ink); font-weight: 700; }
    .brand_mark { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 10px; background: var(--accent); color: var(--surface); font-family: var(--font-mono); font-size: 12px; }
    .topnote { color: var(--muted); font-size: 13px; }
    .hero { padding: 52px 10px 30px; }
    .eyebrow { margin-bottom: 10px; color: var(--accent); font-family: var(--font-mono); font-size: 12px; letter-spacing: 0.12em; }
    h1 { margin-bottom: 14px; font-size: clamp(28px, 4vw, 44px); line-height: 1.18; }
    .hero_desc { max-width: 900px; color: var(--muted); font-size: 16px; }
    .metrics { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
    .metric { min-width: 130px; padding: 12px 16px; border: 1px solid var(--rule); border-radius: 12px; background: var(--surface); }
    .metric strong { display: block; color: var(--accent); font-family: var(--font-mono); font-size: 24px; }
    .metric span { color: var(--muted); font-size: 12px; }
    .toc { display: flex; flex-wrap: wrap; gap: 7px; margin: 0 10px 32px; }
    .toc a { padding: 5px 10px; border: 1px solid var(--rule); border-radius: 999px; background: var(--surface); color: var(--muted); font-size: 12px; }
    .toc a:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
    .diagram { margin: 0 0 38px; padding: 22px; border: 1px solid var(--rule); border-radius: 16px; background: var(--surface); scroll-margin-top: 90px; overflow: hidden; }
    .diagram figcaption { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 18px; }
    .figure_number { flex: none; padding-top: 2px; color: var(--accent); font-family: var(--font-mono); font-size: 12px; }
    .figure_heading { flex: 1; }
    .figure_heading h2 { margin-bottom: 4px; font-size: 20px; line-height: 1.3; }
    .figure_heading p { color: var(--muted); font-size: 13px; }
    .png_link { flex: none; padding: 3px 9px; border: 1px solid var(--rule); border-radius: 999px; font-family: var(--font-mono); font-size: 11px; }
    .diagram_canvas { width: 100%; overflow: auto; padding: 12px; border: 1px solid var(--rule-soft); border-radius: 10px; background: var(--canvas); }
    .mermaid { min-width: max-content; text-align: center; }
    .mermaid svg { display: block; max-width: none !important; height: auto; margin: 0 auto; }
    .overview_svg { display: block; width: 100%; height: auto; }
    .attribute_note { margin-top: 16px; padding: 12px 14px; border-radius: 9px; background: var(--note); color: var(--muted); font-size: 12px; }
    .attribute_note strong { color: var(--ink); }
    .table_notes { margin-top: 10px; color: var(--muted); font-size: 12px; }
    .table_notes summary { cursor: pointer; color: var(--accent); }
    .table_notes ul { padding: 8px 0 0 18px; }
    .table_notes li { margin-bottom: 5px; }
    .table_notes code { color: var(--ink); font-family: var(--font-mono); }
    footer { margin: 40px 0 10px; padding: 22px; border-top: 1px solid var(--rule); }
    footer h2 { margin-bottom: 12px; font-size: 18px; }
    footer .sources ol { padding-left: 1.2rem; color: var(--muted); font-size: 0.85rem; }
    footer .sources li { margin-bottom: 0.5rem; overflow-wrap: break-word; word-break: break-all; }
    footer .sources .src-title { color: var(--ink); word-break: normal; }
    footer .sources .src-url { display: block; margin-top: 0.15rem; color: var(--accent); font-size: 0.82rem; word-break: break-all; }
    sup a { color: var(--accent); text-decoration: none; font-size: 0.75em; font-weight: 600; }
    [hidden] { display: none !important; }
    body.export-mode { padding: 0; background: var(--surface); }
    body.export-mode .topbar, body.export-mode .hero, body.export-mode .toc, body.export-mode footer, body.export-mode .png_link, body.export-mode .table_notes { display: none !important; }
    body.export-mode .page { max-width: none; }
    body.export-mode main { width: max-content; }
    body.export-mode .diagram { width: max-content; min-width: 1100px; max-width: none; margin: 0; border: 0; border-radius: 0; scroll-margin-top: 0; }
    body.export-mode .diagram_canvas { width: max-content; max-width: none; }
    body.export-mode .overview_svg { width: 2320px; max-width: none; }
    @media (max-width: 760px) {
      body { padding: 12px; }
      .topbar { position: static; }
      .topnote { display: none; }
      .hero { padding-top: 34px; }
      .diagram { padding: 14px; }
      .figure_heading h2 { font-size: 17px; }
    }
    @media print {
      body { padding: 0; background: var(--surface); }
      .topbar, .toc, .png_link { display: none !important; }
      .diagram { break-before: page; border: 0; }
      .diagram_canvas { overflow: visible; }
    }
"""

html_doc = f"""<!-- Generated by Trae Work -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>实验室管理系统 · 数据库 ER 图</title>
  <style>
    @font-face {{ font-family: 'InstrumentSans'; src: url('./_shared/fonts/InstrumentSans-Regular.ttf') format('truetype'); font-weight: 400; }}
    @font-face {{ font-family: 'InstrumentSans'; src: url('./_shared/fonts/InstrumentSans-Bold.ttf') format('truetype'); font-weight: 700; }}
    @font-face {{ font-family: 'GeistMono'; src: url('./_shared/fonts/GeistMono-Regular.ttf') format('truetype'); font-weight: 400; }}
    :root {{
      --bg: #f7f8fa; --bg2: #eef4fc; --surface: #ffffff; --glass: rgba(255,255,255,0.88);
      --ink: #1a1a1a; --muted: #5c5c66; --rule: #dfe5ee; --rule-soft: #e9edf2;
      --accent: #3f86ff; --accent2: #17b26a; --accent-soft: #e2edff;
      --canvas: #ffffff; --note: #f3f6fa; --font: 'InstrumentSans', 'Microsoft YaHei', 'PingFang SC', sans-serif;
      --font-mono: 'GeistMono', monospace; --max: 1600px;
    }}
    {css}
  </style>
</head>
<body>
  <div class="page">
    <header class="topbar">
      <a class="brand" href="#00_overview"><span class="brand_mark">ER</span><span>数据库结构图集</span></a>
      <span class="topnote">45 表基线 · 全字段展开 · 本地离线渲染</span>
    </header>
    <section class="hero">
      <p class="eyebrow">LAB MANAGEMENT / DATABASE ER</p>
      <h1>实验室管理系统数据库 ER 图</h1>
      <p class="hero_desc">依据数据库现状梳理与检查表及 45 表现行基线生成<sup><a href="#cite-1">[1]</a></sup><sup><a href="#cite-2">[2]</a></sup>。一张总览用于对接讲解，十二张明细用于逐表逐字段核对。</p>
      <div class="metrics">
        <div class="metric"><strong>13</strong><span>总览与明细图</span></div>
        <div class="metric"><strong>45</strong><span>数据库表完整覆盖</span></div>
        <div class="metric"><strong>691</strong><span>字段完整展开</span></div>
      </div>
    </section>
    <nav class="toc" aria-label="图表目录">{nav_html}</nav>
    <main>{''.join(figure_html)}</main>
    <footer>
      <div class="sources">
        <h2>Sources</h2>
        <ol>
          <li id="cite-1"><span class="src-title">项目组，《数据库现状梳理与检查表》。字段中文含义、用途、预留及遗留口径。</span><a class="src-url" href="../数据库现状梳理与检查表.md" target="_blank" rel="noopener">../数据库现状梳理与检查表.md</a></li>
          <li id="cite-2"><span class="src-title">项目组，new_system_baseline.sql。45 张表、字段类型、主外键及唯一约束。</span><a class="src-url" href="../../sql/new_system_baseline.sql" target="_blank" rel="noopener">../../sql/new_system_baseline.sql</a></li>
        </ol>
      </div>
    </footer>
  </div>
  <script src="./_shared/js/mermaid.min.js"></script>
  <script src="./assets/database_er_table_names.js"></script>
  <script src="./assets/database_er_charts.js"></script>
</body>
</html>
"""

OUT_HTML.write_text(html_doc, encoding="utf-8")
MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
table_names_zh = {name: DOCS[name]["title"] for name in TABLES}
TABLE_NAMES_JS_PATH.write_text(
    "window.DATABASE_TABLE_NAMES_ZH = " + json.dumps(table_names_zh, ensure_ascii=False, indent=2) + ";\n",
    encoding="utf-8",
)
print(f"HTML={OUT_HTML}")
print(f"FIGURES={len(figures)} TABLES={len(TABLES)} FIELDS={manifest['field_count']}")
for figure in figures:
    print(f"{figure['id']}: tables={len(figure['tables'])}, fields={figure['field_count']}")
