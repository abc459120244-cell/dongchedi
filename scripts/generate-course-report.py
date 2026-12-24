#!/usr/bin/env python3
"""生成软件工程实践课项目报告（DOCX）。"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]

BLUE = "1F4E79"
PALE_BLUE = "EAF2F8"
LIGHT_GRAY = "F3F4F6"
BORDER_GRAY = "D9D9D9"
BLACK = RGBColor(0, 0, 0)
WHITE = RGBColor(255, 255, 255)


@dataclass(frozen=True)
class ReportProfile:
    class_name: str = "[请填写班级]"
    student_id: str = "[请填写学号]"
    group: str = ""
    member: str = "姓名待填"
    teacher: str = "[请填写指导教师]"
    submission_date: str = "[请填写提交日期]"
    server_url: str = "[请填写服务器公网IP或域名]"


def normalized_group(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    return text if text.endswith("组") else f"第{text}组"


def report_output_path(profile: ReportProfile) -> Path:
    parts = ["软件工程与UMLX班"]
    group = normalized_group(profile.group)
    if group:
        parts.append(group)
    parts.extend([profile.member or "姓名待填", "车帝选车项目报告.docx"])
    return ROOT / "submission" / "_".join(parts)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, start=110, bottom=90, end=110) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)
    for cell in row.cells:
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.keep_with_next = True


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_run_font(run, name: str = "宋体", size: float | None = None, bold: bool | None = None) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    run.font.color.rgb = BLACK


def configure_style(style, name: str, east_asia: str, size: float, bold: bool = False) -> None:
    style.font.name = name
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east_asia)
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = BLACK


def add_page_number_footer(section) -> None:
    paragraph = section.footer.paragraphs[0]
    paragraph.clear()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run("车帝选车项目报告")
    set_run_font(run, "宋体", 9)
    tab_run = paragraph.add_run()
    tab = OxmlElement("w:ptab")
    tab.set(qn("w:alignment"), "right")
    tab.set(qn("w:relativeTo"), "margin")
    tab.set(qn("w:leader"), "none")
    tab_run._r.append(tab)
    page_run = paragraph.add_run("第 ")
    set_run_font(page_run, "宋体", 9)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)
    end_run = paragraph.add_run(" 页")
    set_run_font(end_run, "宋体", 9)


def add_heading(doc: Document, text: str, level: int = 1):
    paragraph = doc.add_heading(text, level=level)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    paragraph.paragraph_format.space_after = Pt(5)
    for run in paragraph.runs:
        set_run_font(run, "黑体", 15 if level == 1 else 12, True)
    return paragraph


def add_body(doc: Document, text: str, indent: bool = True, bold_prefix: str | None = None) -> None:
    paragraph = doc.add_paragraph(style="Body Text")
    paragraph.paragraph_format.first_line_indent = Cm(0.74) if indent else None
    if bold_prefix and text.startswith(bold_prefix):
        first = paragraph.add_run(bold_prefix)
        set_run_font(first, "宋体", 10.5, True)
        second = paragraph.add_run(text[len(bold_prefix):])
        set_run_font(second, "宋体", 10.5)
    else:
        run = paragraph.add_run(text)
        set_run_font(run, "宋体", 10.5)


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run(item)
        set_run_font(run, "宋体", 10.5)


def add_numbered(doc: Document, items: list[str]) -> None:
    for index, item in enumerate(items, start=1):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.74)
        paragraph.paragraph_format.first_line_indent = Cm(-0.52)
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run(f"{index}. {item}")
        set_run_font(run, "宋体", 10.5)


def add_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    widths: list[float] | None = None,
    font_size: float = 9,
) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    header_row = table.rows[0]
    set_repeat_table_header(header_row)
    prevent_row_split(header_row)
    for index, text in enumerate(headers):
        cell = header_row.cells[index]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, BLUE)
        set_cell_margins(cell)
        if widths:
            cell.width = Cm(widths[index])
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(text)
        set_run_font(run, "黑体", font_size, True)
        run.font.color.rgb = WHITE

    for row_index, values in enumerate(rows):
        row = table.add_row()
        prevent_row_split(row)
        for col_index, text in enumerate(values):
            cell = row.cells[col_index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            set_cell_margins(cell)
            if widths:
                cell.width = Cm(widths[col_index])
            set_cell_shading(cell, "FFFFFF" if row_index % 2 == 0 else LIGHT_GRAY)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(text)
            set_run_font(run, "宋体", font_size)

    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_note(doc: Document, label: str, text: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.5)
    paragraph.paragraph_format.right_indent = Cm(0.5)
    paragraph.paragraph_format.space_before = Pt(5)
    paragraph.paragraph_format.space_after = Pt(6)
    run = paragraph.add_run(label + "：")
    set_run_font(run, "黑体", 10, True)
    run = paragraph.add_run(text)
    set_run_font(run, "宋体", 10)


def build_document(profile: ReportProfile) -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.3)
    section.different_first_page_header_footer = True
    add_page_number_footer(section)

    styles = doc.styles
    configure_style(styles["Normal"], "Times New Roman", "宋体", 10.5)
    configure_style(styles["Body Text"], "Times New Roman", "宋体", 10.5)
    styles["Body Text"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    styles["Body Text"].paragraph_format.space_after = Pt(5)
    configure_style(styles["Title"], "Times New Roman", "黑体", 22, True)
    configure_style(styles["Heading 1"], "Times New Roman", "黑体", 15, True)
    configure_style(styles["Heading 2"], "Times New Roman", "黑体", 12, True)
    for border in styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")

    props = doc.core_properties
    props.title = "基于 Spring Boot 的汽车筛选与推荐系统项目报告"
    props.subject = "软件工程实践课项目报告"
    props.author = profile.member
    props.keywords = "Spring Boot, 汽车推荐, 多端系统, JPA, SSE, Git"

    # 封面
    cover_spacer = doc.add_paragraph()
    cover_spacer.paragraph_format.space_after = Pt(44)
    cover_school = doc.add_paragraph()
    cover_school.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cover_school.add_run("软件工程实践课项目报告")
    set_run_font(run, "黑体", 24, True)
    cover_course = doc.add_paragraph()
    cover_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cover_course.paragraph_format.space_after = Pt(34)
    run = cover_course.add_run("软件工程与 UML")
    set_run_font(run, "宋体", 15, False)
    cover_title = doc.add_paragraph(style="Title")
    cover_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cover_title.paragraph_format.space_after = Pt(45)
    run = cover_title.add_run("基于 Spring Boot 的\n汽车筛选与推荐系统")
    set_run_font(run, "黑体", 24, True)

    cover_rows = [["班    级", profile.class_name], ["学    号", profile.student_id]]
    group = normalized_group(profile.group)
    if group:
        cover_rows.append(["组    别", group])
    cover_rows.extend(
        [
            ["项目成员", profile.member],
            ["项目名称", "车帝选车——汽车筛选与推荐系统"],
            ["指导教师", profile.teacher],
            ["提交日期", profile.submission_date],
        ]
    )
    cover_table = doc.add_table(rows=0, cols=2)
    cover_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cover_table.autofit = False
    for label, value in cover_rows:
        row = cover_table.add_row()
        prevent_row_split(row)
        row.cells[0].width = Cm(4.0)
        row.cells[1].width = Cm(10.0)
        set_cell_margins(row.cells[0], 120, 140, 120, 140)
        set_cell_margins(row.cells[1], 120, 140, 120, 140)
        p0 = row.cells[0].paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r0 = p0.add_run(label)
        set_run_font(r0, "黑体", 12, True)
        p1 = row.cells[1].paragraphs[0]
        r1 = p1.add_run(value)
        set_run_font(r1, "宋体", 12, False)
        r1.font.color.rgb = RGBColor(165, 165, 165) if value.startswith("[") else BLACK

    doc.add_page_break()
    add_heading(doc, "目  录", 1)
    toc_items = [
        "1 项目概述",
        "2 需求分析",
        "3 系统架构与关键技术",
        "4 数据库设计",
        "5 后端业务实现",
        "6 多端前端实现",
        "7 推荐算法与统计模块",
        "8 安全、可靠性与实时通信",
        "9 测试与质量验证",
        "10 Git 协作与版本控制",
        "11 服务器部署方案",
        "12 验收演示与答辩要点",
        "附录 A 主要接口与代码追踪表",
        "附录 B 交付材料清单",
    ]
    for item in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(7)
        r = p.add_run(item)
        set_run_font(r, "宋体", 12)
    add_note(doc, "填写说明", "提交前把方括号中的班级、姓名、指导教师和日期替换为真实信息，再按课程通知要求命名文件。")

    doc.add_page_break()
    add_heading(doc, "1 项目概述", 1)
    add_body(
        doc,
        "车帝选车是一个基于 Spring Boot 的汽车筛选、推荐与多端协作系统。系统以买家选车为主线，"
        "同时为商家提供车源和订单管理，为管理员提供账号与权限管理。三个前端入口共用同一套后端业务和数据库，"
        "覆盖了从浏览车型、智能推荐、预约下单到商家处理订单的完整闭环。"
    )
    add_body(
        doc,
        "项目内置 63 款车型，覆盖 33 个品牌，其中包含 20 款零百加速 5 秒内的性能车。默认使用 H2 文件数据库，"
        "无需额外安装数据库即可运行；部署时切换 MySQL 8。当前共 67 个自动化测试，"
        "覆盖认证、权限、筛选、推荐、多端订单、SSE、评价、审计、图片上传、删除清理和用户管理。"
    )
    add_heading(doc, "1.1 建设目标", 2)
    add_bullets(
        doc,
        [
            "实现前端页面、后端业务与数据库之间的完整增删改查链路。",
            "实现买家、商家、管理员三个角色的协同和权限隔离。",
            "实现买家下单后商家实时收到消息、商家处理后买家实时收到状态的双向互动。",
            "实现可解释的汽车推荐算法、销量排行榜和车型横向对比。",
            "通过 Git 分支、提交、合并、回滚和远程同步展示完整软件工程过程。",
            "提供 Docker Compose、MySQL、Nginx 和 systemd 部署方案。",
        ],
    )
    add_heading(doc, "1.2 项目特点", 2)
    add_table(
        doc,
        ["特点", "实现方式", "验收价值"],
        [
            ["前后端数据库贯通", "表单提交 → Controller → Service → JPA → H2/MySQL", "可现场修改车源、订单和用户并查库验证"],
            ["多端实时互动", "Session 认证 + SSE + notification 落库", "买家下单后商家无需刷新即可收到消息"],
            ["三个角色界面", "买家端、商家端、管理端独立入口", "体现多端系统和权限协作"],
            ["功能覆盖较完整", "筛选、推荐、对比、收藏、评价、上传、审计", "可支撑较丰富的现场验收"],
            ["工程化测试", "JUnit 5 + MockMvc，共 67 项", "关键业务和权限边界可自动回归"],
            ["版本历史清晰", "功能分支、非快进合并、错误回滚", "体现 Git 与远程仓库协作流程"],
        ],
        [3.5, 7.0, 5.5],
    )

    add_heading(doc, "2 需求分析", 1)
    add_heading(doc, "2.1 角色与用例", 2)
    add_table(
        doc,
        ["角色", "主要用例", "权限边界"],
        [
            ["买家 USER", "注册登录、筛选车型、推荐、对比、收藏、评价、预约、查看订单", "只能修改自己的收藏、评价和订单"],
            ["商家 MERCHANT", "管理本店车源、上传图片、处理订单、查看日志、导出 CSV", "只能管理 dealer_id 等于本人 id 的车源与订单"],
            ["管理员 ADMIN", "查看全部车源订单、搜索用户、启用禁用、调整角色", "可访问 admin 接口，但不能修改自己的状态和角色"],
            ["系统", "校验参数、维护 Session、发送 SSE、记录审计日志、清理上传文件", "事务和权限由服务端统一控制"],
        ],
        [3.1, 7.6, 5.3],
    )
    add_heading(doc, "2.2 功能需求", 2)
    add_numbered(
        doc,
        [
            "车型查询：支持 11 个筛选维度、关键字搜索、7 种排序和后端分页。",
            "智能推荐：根据预算、场景、能源偏好、座位数和优先级输出带理由的推荐结果。",
            "多车型对比：选择 2 至 4 款车比较价格、尺寸、动力、续航和配置。",
            "用户认证：支持注册、登录、退出、失败锁定和账号禁用。",
            "预约订单：买家提交预约试驾、询价或意向定金，订单归属于对应商家。",
            "实时消息：订单创建和状态变化通过 SSE 推送，并在 notification 表持久化。",
            "车源管理：商家新增、修改、上下架、删除车源，管理员可管理全部车源。",
            "图片上传：商家上传 JPG、PNG、WebP 实拍图，系统限制格式与大小。",
            "评价与审计：登录用户可评价车型；关键操作进入 operation_log。",
            "用户管理：管理员可禁用账号和调整角色，禁用后 Session 与 SSE 立即失效。",
        ],
    )
    add_heading(doc, "2.3 非功能需求", 2)
    add_table(
        doc,
        ["类别", "要求", "设计措施"],
        [
            ["安全性", "防止越权、明文密码和禁用账号继续访问", "BCrypt、服务端 Session、拦截器、服务层归属校验"],
            ["一致性", "数据库、订单、通知和图片清理保持一致", "JPA 事务、事务提交后清理文件"],
            ["可用性", "PC 与手机可访问，实时消息无需刷新", "响应式 CSS、SSE、表格局部横向滚动"],
            ["可维护性", "分层清晰、接口和核心流程可追踪", "Controller/Service/Repository 分层与文档"],
            ["可测试性", "关键流程和异常边界可自动验证", "MockMvc 集成测试与独立测试配置"],
            ["可部署性", "支持本地 H2 与服务器 MySQL", "Profile、环境变量、Docker Compose、命名卷"],
        ],
        [3.1, 5.4, 7.5],
    )

    add_heading(doc, "3 系统架构与关键技术", 1)
    add_heading(doc, "3.1 总体架构", 2)
    add_body(
        doc,
        "系统采用前后端一体部署结构。浏览器通过静态页面访问买家端、商家端和管理端；页面使用 fetch 调用 REST API，"
        "并使用 EventSource 建立 SSE 长连接。Spring MVC 完成路由和参数解析，Service 执行业务、权限和事务，"
        "Spring Data JPA 负责数据持久化。"
    )
    add_table(
        doc,
        ["层次", "主要组件", "职责"],
        [
            ["表示层", "index.html、merchant.html、admin.html 与对应 JS/CSS", "展示页面、收集用户操作、调用接口"],
            ["接口层", "CarController、OrderController、MerchantController、AdminController 等", "接收 URL 参数、读取 Session 用户、返回 JSON"],
            ["业务层", "CarQueryService、RecommendService、OrderService、AdminService 等", "筛选推荐、权限判断、事务、审计、消息通知"],
            ["数据层", "JPA Repository、Entity", "映射数据库表并执行持久化操作"],
            ["数据存储", "H2 文件数据库 / MySQL 8", "保存车型、用户、订单、消息、评价和日志"],
            ["文件存储", "uploads/cars", "保存商家上传的车源实拍图"],
        ],
        [2.8, 7.5, 5.7],
    )
    add_heading(doc, "3.2 技术选型", 2)
    add_table(
        doc,
        ["层面", "技术", "选择原因"],
        [
            ["后端框架", "Spring Boot 3.5、Spring MVC", "生态成熟，便于 REST API、事务和测试"],
            ["数据访问", "Spring Data JPA、Hibernate", "对象关系映射清晰，兼容 H2 与 MySQL"],
            ["认证", "BCrypt、HttpSession、拦截器", "适合课程项目，登录态和角色校验直观"],
            ["实时通信", "Server-Sent Events", "服务端单向推送订单，部署和调试成本较低"],
            ["前端", "原生 HTML、CSS、JavaScript", "无构建依赖，便于现场追踪 URL 与代码"],
            ["测试", "JUnit 5、AssertJ、MockMvc", "能覆盖真实 Controller-Service-Database 链路"],
            ["部署", "Docker Compose、Nginx", "统一启动应用、数据库和反向代理"],
        ],
        [3.2, 5.3, 7.5],
    )
    add_heading(doc, "3.3 代码分层", 2)
    add_body(
        doc,
        "后端位于 src/main/java/com/dongchedi/car。controller 负责 URL 路由，service 负责业务流程，"
        "repository 和 repository.jpa 负责数据访问，entity 对应数据库表，dto 隔离请求响应结构，"
        "security 保存登录与角色拦截器，config 完成初始化、上传目录和 MVC 配置。"
    )

    add_heading(doc, "4 数据库设计", 1)
    add_body(
        doc,
        "系统包含 7 张核心业务表。实体类使用 JPA 注解声明主键、索引和字段约束，"
        "数据库表随本地 H2 或部署 MySQL 保持同一结构。"
    )
    add_table(
        doc,
        ["表名", "作用", "关键字段"],
        [
            ["car", "车型与商家车源", "id、name、brand、price、dealer_id、status、photo_url"],
            ["user_account", "买家、商家和管理员", "id、username、role、password_hash、enabled"],
            ["favorite", "用户收藏", "user_id、car_id，组合唯一"],
            ["car_order", "预约试驾、询价与意向订单", "car_id、car_name、dealer_id、buyer_id、status"],
            ["notification", "站内消息", "user_id、type、title、content、read_flag"],
            ["review", "车主评价", "car_id、user_id、rating、content"],
            ["operation_log", "车源、订单和账号操作审计", "operator_id、action、target_type、target_id、detail"],
        ],
        [3.4, 5.2, 7.4],
    )
    add_heading(doc, "4.1 关系说明", 2)
    add_bullets(
        doc,
        [
            "一个商家可以拥有多条 car，car.dealer_id 指向 user_account.id。",
            "一个用户可收藏多款车型、发表多条评价并提交多张订单。",
            "一条订单保存 car_name 快照；即使车源被删除，历史订单仍能展示原车型名称。",
            "每个用户可以有多条 notification；SSE 只是即时传输通道，消息正文仍落入数据库。",
            "operation_log 记录操作者和目标对象，用于追踪车源、订单和账号管理过程。",
        ],
    )
    add_heading(doc, "4.2 数据库配置", 2)
    add_table(
        doc,
        ["环境", "数据库", "配置"],
        [
            ["本地开发与测试", "H2", "data/dongchedi.mv.db；测试使用 H2 内存库"],
            ["服务器部署", "MySQL 8", "通过 DB_HOST、DB_NAME、DB_USER、DB_PASSWORD 注入"],
            ["车源图片", "文件系统", "默认 uploads/cars；Docker 使用 app-uploads 持久化卷"],
        ],
        [4.0, 3.4, 8.6],
    )

    add_heading(doc, "5 后端业务实现", 1)
    add_heading(doc, "5.1 车型查询与商家车源", 2)
    add_body(
        doc,
        "CarController 接收筛选、排序和分页参数，CarQueryService 规范参数并结合仓库数据执行多条件过滤。"
        "商家车源接口位于 MerchantController，认证拦截器先确认 MERCHANT 或 ADMIN 角色，"
        "MerchantCarService 再检查车辆是否属于当前商家。"
    )
    add_body(
        doc,
        "车源删除流程在业务事务中删除收藏关系、评价和车型记录，并在事务成功提交后删除磁盘图片。"
        "订单不会被级联删除，因为实体中保存了车型名称快照，可以保留交易历史。"
    )
    add_heading(doc, "5.2 预约订单处理", 2)
    add_body(
        doc,
        "买家提交订单时，OrderService 校验车型名称、联系方式、订单类型和商家归属，生成 PENDING 状态订单。"
        "服务同时写入商家 notification，并调用 RealtimeNotifier 推送给商家。商家处理订单后，"
        "订单状态更新为 CONFIRMED、REJECTED 或 COMPLETED，并再次通过 SSE 通知买家。"
    )
    add_heading(doc, "5.3 图片上传", 2)
    add_body(
        doc,
        "CarPhotoService 校验文件非空、大小不超过 5MB、格式属于 JPG、PNG 或 WebP，"
        "将文件保存到 dongchedi.upload.dir 下的 cars 目录。系统使用规范化路径检查阻止目录穿越，"
        "数据库只保存 /uploads/cars/ 开头的相对地址。替换图片或删除图片会清理旧文件。"
    )
    add_heading(doc, "5.4 用户管理", 2)
    add_body(
        doc,
        "AdminService 提供用户列表、启用禁用和角色调整。管理员不能禁用自己或修改自己的角色。"
        "账号禁用后，登录服务拒绝新登录，登录拦截器使已有会话在下一次请求时失效；"
        "同时服务在事务提交后通知并断开该用户已打开的 SSE 连接。"
    )
    add_heading(doc, "5.5 审计日志", 2)
    add_body(
        doc,
        "AuditService 记录车源新增、修改、上下架、删除、图片上传、图片删除、订单处理和账号管理。"
        "日志保存操作者、操作类型、目标类型、目标 id、详情和时间，商家只能查看本店相关记录，管理员可查看全部。"
    )

    add_heading(doc, "6 多端前端实现", 1)
    add_heading(doc, "6.1 页面分工", 2)
    add_table(
        doc,
        ["入口", "脚本", "主要内容"],
        [
            ["/index.html", "/js/app.js", "筛选分页、推荐、销量榜、对比、收藏、评价、下单、SSE"],
            ["/merchant.html", "/js/merchant.js", "车源 CRUD、图片上传、订单处理、日志、CSV、SSE"],
            ["/admin.html", "/js/admin.js", "用户统计、搜索、禁用启用、角色调整"],
        ],
        [3.2, 3.8, 9.0],
    )
    add_heading(doc, "6.2 前端到后端的调用方式", 2)
    add_bullets(
        doc,
        [
            "普通查询使用 GET，参数放在查询字符串中，由 Controller 参数绑定并交给 Service。",
            "新增、修改、状态切换和管理操作用 POST 或 PUT，JSON 请求体由 Jackson 转为 DTO。",
            "图片上传使用 FormData 和 multipart/form-data，后端以 MultipartFile 接收。",
            "登录态通过浏览器自动携带 JSESSIONID，前端无法伪造当前用户 id。",
            "EventSource 连接 /api/notifications/stream，监听 connected、order、notification 和 account-disabled。",
        ],
    )
    add_heading(doc, "6.3 响应式与交互修复", 2)
    add_body(
        doc,
        "页面使用原生 CSS 响应式布局。车型翻页后仅更新列表区域，避免整个页面滚动到下方。"
        "商家端和管理端的宽表格放入 table-scroll 容器，在手机上仅表格局部横向滚动，"
        "顶部导航和操作栏可以正常换行。"
    )

    add_heading(doc, "7 推荐算法与统计模块", 1)
    add_heading(doc, "7.1 可解释推荐模型", 2)
    add_body(
        doc,
        "推荐模块先按预算上限、能源偏好等条件形成候选集，再对预算、场景、能源、口碑、销量、空间、"
        "能耗和动力八个维度归一化，并按用户选择优先级的权重求和。结果包含推荐理由和各维度得分，"
        "因此能解释某款车为什么排在前面。"
    )
    add_table(
        doc,
        ["优先级", "侧重维度", "适用场景"],
        [
            ["综合", "预算、空间、经济、动力、口碑均衡", "没有明确偏好时使用"],
            ["经济性", "能耗和预算占比更高", "通勤、家用成本敏感"],
            ["动力", "功率和零百加速占比更高", "性能车偏好"],
            ["空间", "座位数和轴距占比更高", "家庭多人出行"],
            ["口碑", "用户评分和销量占比更高", "关注评价与市场表现"],
        ],
        [3.2, 6.5, 6.3],
    )
    add_heading(doc, "7.2 统计与排行榜", 2)
    add_body(
        doc,
        "StatisticsService 汇总车型总数、品牌数、能源分布、价格分布和场景分布，生成品牌销量榜和车型销量榜。"
        "车型榜支持 ALL、NEW_ENERGY、TRADITIONAL、PERFORMANCE 等范围，并可按品牌或车身形式筛选。"
    )

    add_heading(doc, "8 安全、可靠性与实时通信", 1)
    add_heading(doc, "8.1 认证与授权", 2)
    add_table(
        doc,
        ["风险", "防治措施"],
        [
            ["明文密码泄露", "数据库只保存 BCrypt 哈希，接口不返回 passwordHash"],
            ["账号枚举", "用户名不存在时仍执行哈希比较，错误提示保持统一"],
            ["暴力登录", "按用户名统计失败次数，达到阈值后临时锁定"],
            ["Session 固定攻击", "登录成功后销毁旧 Session 并创建新会话"],
            ["水平越权", "收藏、订单、评价和车源操作均使用 Session 用户 id 并检查归属"],
            ["垂直越权", "AdminRequiredInterceptor 与 MerchantRequiredInterceptor 在服务端校验角色"],
        ],
        [5.0, 11.0],
    )
    add_heading(doc, "8.2 事务与异常处理", 2)
    add_bullets(
        doc,
        [
            "涉及多步写入的业务使用 @Transactional，保证订单、通知或清理操作在失败时回滚。",
            "图片文件删除注册在事务提交后执行，避免数据库回滚而文件已被删除。",
            "GlobalExceptionHandler 将参数错误、业务冲突、权限错误和未找到资源转换为统一 JSON。",
            "兜底异常只返回通用提示并在服务端记录日志，不暴露内部堆栈。",
        ],
    )
    add_heading(doc, "8.3 SSE 实时通信", 2)
    add_body(
        doc,
        "RealtimeNotifier 使用 ConcurrentHashMap 保存每个用户对应的 SseEmitter 列表。"
        "连接建立后发送 connected；订单事件触发 order 推送；站内消息触发 notification 事件。"
        "账号被禁用时发送 account-disabled，主动 complete 连接；前端关闭 EventSource，避免浏览器持续重连。"
    )

    add_heading(doc, "9 测试与质量验证", 1)
    add_heading(doc, "9.1 自动化测试", 2)
    add_body(
        doc,
        "项目使用 JUnit 5、AssertJ 和 MockMvc 编写 67 个测试。测试环境使用 H2 内存数据库和独立上传目录，"
        "既能覆盖真实 Spring 容器、数据库映射和 Session 拦截器，又不会污染正式数据。"
    )
    add_table(
        doc,
        ["测试类", "覆盖重点"],
        [
            ["AuthControllerTest", "注册、登录、退出、Session、权限与异常参数"],
            ["CarControllerTest", "车型筛选、排序、分页、详情与对比"],
            ["MerchantOrderFlowTest", "商家车源 CRUD 与买家订单处理闭环"],
            ["PhotoAndAdminTest", "图片上传删除、删除清理、用户管理、禁用 SSO/SSE"],
            ["RecommendControllerTest", "推荐请求、排序、预算与边界"],
            ["ReviewAndAuditTest", "评价、评价删除、审计日志"],
            ["AuthServiceTest / CarQueryServiceTest / RecommendServiceTest / StatisticsServiceTest", "核心业务单元测试"],
        ],
        [7.4, 8.6],
    )
    add_heading(doc, "9.2 本次验证结果", 2)
    add_bullets(
        doc,
        [
            "mvn clean package 构建成功，67 个测试全部通过。",
            "app.js、merchant.js、admin.js 均通过 Node 语法检查。",
            "禁用账号后已有会话返回 401，SSE 连接计数归零。",
            "删除车源后图片接口返回 404，关联评价数量为 0。",
            "本地与远程仓库的文件、提交历史和分支结构通过脚本比对一致。",
        ],
    )

    add_heading(doc, "10 Git 协作与版本控制", 1)
    add_heading(doc, "10.1 分支与提交", 2)
    add_body(
        doc,
        "项目采用 main 主分支和功能分支模式。每个模块在 feature、fix 或 docs 分支完成，自测后提交，"
        "再使用 --no-ff 合并回 main，保留分支结构。提交信息采用“类型: 摘要”并附具体变更点。"
    )
    add_table(
        doc,
        ["分支示例", "工作内容"],
        [
            ["feature/car-query", "车型多条件筛选与分页"],
            ["feature/recommend-engine", "智能推荐算法"],
            ["feature/user-auth", "登录、Session、收藏与角色"],
            ["feature/database-multi-client", "数据库持久化与多端订单"],
            ["feature/photo-admin", "图片上传与管理端用户管理"],
            ["fix/delete-car-cleanup", "删除车源时清理图片和评价"],
            ["feat/account-security-guide", "禁用账号断开 SSE 与生成指南"],
        ],
        [6.0, 10.0],
    )
    add_heading(doc, "10.2 版本回滚演练", 2)
    add_body(
        doc,
        "项目保留了一次真实的错误提交和回滚：错误提交为排序结果加入错误的单键缓存，"
        "导致不同筛选条件复用结果。CarSortCacheBugTest 暴露问题后，使用 git revert 生成反向提交恢复正确状态；"
        "同时在练习分支演示 git reset --hard 与 reflog 找回，满足版本回滚要求。"
    )
    add_heading(doc, "10.3 远程仓库", 2)
    add_table(
        doc,
        ["项目", "内容"],
        [
            ["远程平台", "GitHub"],
            ["仓库地址", "https://github.com/abc459120244-cell/dongchedi"],
            ["主分支", "main"],
            ["同步校验", "scripts/verify-sync.ps1 比对提交、文件、内容和分支"],
            ["提交作者", "一人独立完成，提交邮箱与 GitHub 账号绑定邮箱一致"],
        ],
        [4.5, 11.5],
    )

    add_heading(doc, "11 服务器部署方案", 1)
    add_body(
        doc,
        "仓库提供 Dockerfile、docker-compose.yml、Nginx 配置、systemd 服务文件和一键部署脚本。"
        "Docker Compose 同时启动 MySQL 8、Spring Boot 应用和 Nginx，应用通过环境变量读取数据库连接信息，"
        "mysql-data 与 app-uploads 命名卷分别持久化数据库和车源图片。"
    )
    add_table(
        doc,
        ["步骤", "命令或操作", "结果"],
        [
            ["1", "准备云服务器并安装 Docker", "服务器具备部署运行环境"],
            ["2", "克隆 GitHub 仓库", "服务器取得完整代码与部署文件"],
            ["3", "sudo bash deploy/deploy-ubuntu.sh", "构建并启动 MySQL、应用和 Nginx"],
            ["4", "放行安全组 80/443 端口", "外网可访问服务"],
            ["5", "手机流量访问 http://服务器IP/", "验证不同网络访问"],
        ],
        [2.0, 7.6, 6.4],
    )
    add_note(
        doc,
        "部署状态",
        "仓库中的部署方案和持久化配置已完成；正式公网地址应在真实云服务器部署成功后填写："
        f"http://{profile.server_url}/。",
    )

    add_heading(doc, "12 验收演示与答辩要点", 1)
    add_heading(doc, "12.1 三分钟演示顺序", 2)
    add_numbered(
        doc,
        [
            "先展示买家端：筛选性能车、打开推荐、查看销量榜和车型详情。",
            "买家登录并提交预约，展示订单写入数据库。",
            "切换商家端：无需刷新出现新订单提醒，商家确认订单。",
            "回到买家端：实时收到订单状态变化。",
            "商家修改车源价格或上传图片，买家端刷新后看到变化。",
            "管理员禁用测试账号：旧会话返回 401，SSE 断开；重新启用后恢复。",
            "展示 GitHub 提交历史、功能分支、合并记录、回滚记录和部署访问。",
        ],
    )
    add_heading(doc, "12.2 常见答辩问题", 2)
    add_table(
        doc,
        ["问题", "回答要点"],
        [
            ["如何证明数据真的进了数据库？", "表单调用 Controller，Service 使用 JPA save，再由当前 Session 中的用户 id 查询，重启后数据仍在。"],
            ["为什么商家不能改别人的车源？", "MerchantCarService.requireOwned 比较 Session 用户 id 与 car.dealer_id，非管理员不相等时返回 403。"],
            ["SSE 消息会不会丢？", "推送前先写 notification 表；即使连接断开，刷新或下次打开仍能查询历史消息。"],
            ["推荐结果如何解释？", "模型返回总分、推荐理由和每个维度的权重与贡献分。"],
            ["为什么删除图片要放在事务提交后？", "防止数据库删除回滚时磁盘文件已经被提前删除，造成数据与文件不一致。"],
            ["如何追踪一个 URL 的代码？", "浏览器 Network 查到请求 URL；静态 JS 搜索 URL；后端找 @RequestMapping；再进入 Service 和 JpaRepository。"],
        ],
        [5.6, 10.4],
    )

    add_heading(doc, "附录 A 主要接口与代码追踪表", 1)
    add_body(
        doc,
        "现场回答“某个网址对应哪些代码”时，按“浏览器 JS 调用点 → Controller → Service → Repository → Entity/数据库”"
        "的顺序追踪。下表给出主要链路。"
    )
    add_table(
        doc,
        ["请求", "前端入口", "后端控制器", "核心业务与数据"],
        [
            ["GET /api/cars", "js/app.js 的 loadCars", "CarController.list", "CarQueryService → CarRepository → car"],
            ["POST /api/recommend", "js/app.js 推荐表单", "RecommendController", "RecommendService → CarRepository"],
            ["POST /api/auth/login", "app.js/merchant.js/admin.js", "AuthController.login", "AuthService → UserRepository → user_account"],
            ["POST /api/orders", "js/app.js submitOrder", "OrderController.create", "OrderService → OrderJpaRepository/NotificationJpaRepository"],
            ["GET /api/merchant/cars", "js/merchant.js loadCars", "MerchantController", "MerchantCarService → CarJpaRepository"],
            ["POST /api/merchant/cars", "js/merchant.js submitCarForm", "MerchantController.create", "MerchantCarService → car"],
            ["POST /api/merchant/cars/{id}/photo", "js/merchant.js submitCarForm", "MerchantController.uploadPhoto", "CarPhotoService → uploads + car.photo_url"],
            ["PUT /api/merchant/orders/{id}/status", "js/merchant.js 订单处理", "MerchantController/OrderController", "OrderService → car_order + notification + SSE"],
            ["POST /api/admin/users/{id}/enabled", "js/admin.js toggleEnabled", "AdminController.setEnabled", "AdminService → user_account + RealtimeNotifier"],
            ["GET /api/notifications/stream", "app.js/merchant.js connectStream", "NotificationController.stream", "RealtimeNotifier → SseEmitter"],
        ],
        [3.1, 3.3, 4.1, 5.5],
        font_size=8.2,
    )

    appendix_b = add_heading(doc, "附录 B 交付材料清单", 1)
    appendix_b.paragraph_format.page_break_before = True
    add_table(
        doc,
        ["材料", "位置或命名", "提交前检查"],
        [
            ["项目源代码", "GitHub 仓库与代码压缩包", "工作区干净、测试通过、提交历史完整"],
            ["项目报告", "本文档转换的 DOCX/PDF", "填写班级、姓名、指导教师、日期"],
            ["运行演示", "本地或云服务器访问地址", "准备买家、商家、管理员三个账号"],
            ["部署材料", "deploy 目录", "服务器部署后填写真实公网地址"],
            ["答辩手册", "docs/答辩与代码追踪手册.md", "熟悉三个主要 URL 的前后端追踪"],
            ["邮件命名", "软件工程与UMLX班第X组_姓名_项目名", "按通知要求发送到指定邮箱"],
        ],
        [3.6, 6.1, 6.3],
    )
    add_note(
        doc,
        "重要提醒",
        "项目必须由本人到场答辩。报告可以帮助整理思路，但应能独立说明 Controller、Service、Repository、"
        "数据库表以及浏览器页面之间的关系。",
    )

    return doc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--class-name", default="[请填写班级]")
    parser.add_argument("--student-id", default="[请填写学号]")
    parser.add_argument("--group", default="", help="单人项目可留空；填写 3 时生成“第3组”")
    parser.add_argument("--member", default="姓名待填")
    parser.add_argument("--teacher", default="[请填写指导教师]")
    parser.add_argument("--submission-date", default="[请填写提交日期]")
    parser.add_argument("--server-url", default="[请填写服务器公网IP或域名]")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    profile = ReportProfile(
        class_name=args.class_name,
        student_id=args.student_id,
        group=args.group,
        member=args.member,
        teacher=args.teacher,
        submission_date=args.submission_date,
        server_url=args.server_url,
    )
    output = args.output.resolve() if args.output else report_output_path(profile)
    output.parent.mkdir(parents=True, exist_ok=True)
    document = build_document(profile)
    document.save(output)
    print(output)


if __name__ == "__main__":
    main()
