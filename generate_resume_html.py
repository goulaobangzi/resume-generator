"""
简历自动生成脚本 v2.0 - HTML + Playwright → PDF
用法：python generate_resume_html.py resume_data.json [输出目录]
输出：{姓名} {目标岗位} {电话}.pdf  +  {姓名} {目标岗位} {电话}.html
"""

import json
import sys
import os
from pathlib import Path
from html import escape
from playwright.sync_api import sync_playwright

try:
    import pikepdf
    _PIKEPDF = True
except ImportError:
    _PIKEPDF = False


# ──────────────────────────────────────────────
# HTML 模板构建
# ──────────────────────────────────────────────

CSS = """
@page {
    size: 210mm 297mm;
    margin: 0;
}

* { margin: 0; padding: 0; box-sizing: border-box; }

:root {
    --bg:      #F5F5F7;   /* 原版背景色 rgb(0.9608,0.9608,0.9686) */
    --accent:  #4183FF;   /* 原版蓝色  rgb(0.2549,0.5137,1.0)    */
    --black:   #000000;
    /* 字体：中文用宋体，英文用 Georgia（专业衬线体） */
    --font: 'SimSun', 'NSimSun', 'STSong', 'Source Han Serif CN', serif;
    --font-en: 'Calibri', 'Georgia', 'Times New Roman', serif;
}

::-webkit-scrollbar { display: none; }

html, body {
    margin: 0;
    padding: 0;
    background: var(--bg);
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
    scrollbar-width: none;
    width: 210mm;
    overflow-x: hidden;
}

body {
    font-family: var(--font);
    font-size: 9pt;
    color: var(--black);
    line-height: 1.45;
}

/* ══ 页面容器 ══ */
.page {
    width: 210mm;
    margin: 0;
    padding-bottom: 8mm;
    background: var(--bg);
    overflow: hidden;
}

/* ══ 蓝色波浪头部 ══
   全宽蓝色，无偏移，使用 overflow: hidden 在 .page 上居中 */
.header-banner {
    width: 100%;
    background: var(--accent);
    height: 30mm;
    position: relative;
    overflow: visible;
}

/* 装饰性线条覆盖层（原版图案：黑底白线，mix-blend screen → 显示白线） */
.header-banner::before {
    content: '';
    position: absolute;
    inset: 0;
    background-image: var(--banner-img, none);
    background-size: 100% 100%;
    background-repeat: no-repeat;
    opacity: 0.22;
    mix-blend-mode: screen;
    pointer-events: none;
}

/* 波浪弧形下边缘 — 宽而平缓，模仿原版 */
.header-banner::after {
    content: '';
    position: absolute;
    bottom: -10mm;
    left: -10%;
    width: 120%;
    height: 16mm;
    background: var(--bg);
    border-radius: 50%;
    z-index: 1;
}

/* ══ 头像圆形 ══
   原版：圆形，75pt≈26.5mm，居中，顶部约在banner 40% 位置 */
.header-photo-wrap {
    display: flex;
    justify-content: center;
    margin-top: -16mm;
    position: relative;
    z-index: 10;
}

.header-photo {
    width: 26.5mm;
    height: 26.5mm;
    border-radius: 50%;
    object-fit: cover;
    border: 3px solid #e8e8ec;
    box-shadow: 0 2px 8px rgba(0,0,0,0.18);
    background: #ccc;
}

.header-photo-placeholder {
    width: 26.5mm;
    height: 26.5mm;
    border-radius: 50%;
    background: #c0c0c8;
    border: 3px solid #e8e8ec;
    box-shadow: 0 2px 8px rgba(0,0,0,0.18);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-size: 8pt;
}

/* ══ 姓名 + 联系信息（居中） ══ */
.header-info {
    text-align: center;
    padding: 4mm 13mm 5mm;
}

.header-name {
    font-size: 15pt;
    font-weight: 700;
    color: var(--black);
    letter-spacing: 2px;
    line-height: 1.25;
    margin-bottom: 4pt;
}

.header-row {
    font-size: 9pt;
    color: var(--black);
    line-height: 1.7;
}

.header-row .sep {
    margin: 0 4pt;
    color: #888;
}

/* ══ 正文区域（左右边距 13mm，对应 36.75pt） ══ */
.content {
    padding: 0 13mm;
}

/* ══ 章节标题（蓝色 + 蓝色下划线） ══
   原版：10.5pt bold，蓝色文字，下方紧跟 0.75pt 蓝色分隔线 */
.section-title {
    font-size: 10.5pt;
    font-weight: 700;
    color: var(--accent);
    margin-top: 8pt;
    margin-bottom: 0;
    line-height: 1.4;
}

.section-divider {
    height: 0.75pt;
    background: var(--accent);
    margin-bottom: 5pt;
}

/* ══ 个人简介 ══ */
.summary p {
    font-size: 9pt;
    color: var(--black);
    margin-bottom: 3pt;
    text-align: justify;
    line-height: 1.55;
}

/* ══ 经历条目 ══ */
.entry { margin-bottom: 4pt; }

.entry-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
}

.entry-company {
    font-size: 9pt;
    font-weight: 700;
    color: var(--black);
}

.entry-city {
    font-size: 9pt;
    color: var(--black);
}

.entry-sub {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 3pt;
}

.entry-title { font-size: 9pt; color: var(--black); }
.entry-dept  { font-size: 9pt; color: var(--black); margin-left: 4pt; }
.entry-date  { font-size: 9pt; color: var(--black); white-space: nowrap; }

/* ══ Bullet 工作内容 ══ */
.resp-list { list-style: none; }

.resp-item {
    font-size: 9pt;
    color: var(--black);
    margin-bottom: 2.5pt;
    padding-left: 10pt;
    text-indent: -10pt;
    text-align: justify;
    line-height: 1.55;
}

.resp-item::before {
    content: "• ";
    color: var(--accent);
    font-size: 10pt;
    line-height: 1;
}

.resp-tag { font-weight: 700; color: var(--black); }

/* ══ 项目 ══ */
.project-item {
    font-size: 9pt;
    color: var(--black);
    margin-bottom: 2.5pt;
    padding-left: 10pt;
    text-indent: -10pt;
    text-align: justify;
    line-height: 1.55;
}

.project-item::before { content: "• "; color: var(--accent); }
.project-name { font-weight: 700; color: var(--black); }

.sub-section-title {
    font-size: 9pt;
    font-weight: 700;
    color: var(--black);
    margin-top: 4pt;
    margin-bottom: 2pt;
}

/* ══ 专业技能 ══ */
.skill-item {
    font-size: 9pt;
    color: var(--black);
    margin-bottom: 2.5pt;
    padding-left: 10pt;
    text-indent: -10pt;
    text-align: justify;
    line-height: 1.55;
}

.skill-item::before { content: "• "; color: var(--accent); }
.skill-cat { font-weight: 700; color: var(--black); }

/* ══ 其他 ══ */
.other-item {
    font-size: 9pt;
    color: var(--black);
    margin-bottom: 2pt;
    padding-left: 10pt;
    text-indent: -10pt;
    line-height: 1.55;
}

.other-item::before { content: "• "; color: var(--accent); }
.other-label { font-weight: 700; color: var(--black); }

/* ══ 教育/工作以外 描述行 ══ */
.edu-highlight,
.extra-desc {
    font-size: 9pt;
    color: var(--black);
    margin-bottom: 2pt;
    padding-left: 10pt;
    text-indent: -10pt;
    text-align: justify;
    line-height: 1.55;
}

.edu-highlight::before,
.extra-desc::before { content: "• "; color: var(--accent); }

/* ══ 英文简历字体覆盖 ══ */
body.lang-en,
body.lang-en * {
    font-family: var(--font-en) !important;
}

body.lang-en .header-name {
    font-family: var(--font-en) !important;
    letter-spacing: 0.5px;
}

@media print {
    html, body { background: var(--bg); }
    .page { margin: 0; }
    /* 不使用 page-break-inside: avoid 否则 Chromium 会产生大片空白 */
}
"""


def e(text):
    """HTML escape shorthand"""
    return escape(str(text)) if text else ""


def file_url(path: str) -> str:
    """Convert a filesystem path to a file:// URL for use in HTML src/url()."""
    if not path:
        return ""
    path = path.replace("\\", "/")
    if not path.startswith("/"):
        path = "/" + path
    return "file://" + path


def build_header_html(h, photo_path=None, banner_path=None):
    name = e(h.get("name", ""))

    contact_parts = []
    if h.get("phone"):    contact_parts.append(e(h["phone"]))
    if h.get("email"):    contact_parts.append(e(h["email"]))
    if h.get("location"): contact_parts.append(e(h["location"]))
    contact_line = ' <span class="sep">|</span> '.join(contact_parts)

    basic_parts = []
    if _LANG == "en":
        if h.get("age"):    basic_parts.append(f'Age {h["age"]}')
        if h.get("gender"): basic_parts.append("Male" if h.get("gender") == "男" else ("Female" if h.get("gender") == "女" else e(h["gender"])))
    else:
        # Chinese: age and gender only (no height/weight/hometown/political)
        if h.get("age"):    basic_parts.append(f'{h["age"]}岁')
        if h.get("gender"): basic_parts.append(e(h["gender"]))
    basic_line = ' <span class="sep">|</span> '.join(basic_parts)

    intent_parts = []
    if _LANG == "en":
        status_map = {"在职": "Employed", "离职": "Available", "应届生": "New Graduate"}
        if h.get("job_status"):      intent_parts.append(status_map.get(h["job_status"], e(h["job_status"])))
        if h.get("target_role"):     intent_parts.append(e(h["target_role"]))
        if h.get("expected_salary"): intent_parts.append(e(h["expected_salary"]))
    else:
        if h.get("job_status"):      intent_parts.append(e(h["job_status"]))
        # target_city: only add if different from location to avoid duplicate
        tc = h.get("target_city", "")
        loc = h.get("location", "")
        if tc and tc != loc:         intent_parts.append(e(tc))
        if h.get("target_role"):     intent_parts.append(e(h["target_role"]))
        if h.get("expected_salary"): intent_parts.append(e(h["expected_salary"]))
    intent_line = ' <span class="sep">|</span> '.join(intent_parts)

    if photo_path:
        photo_html = f'<img class="header-photo" src="{file_url(photo_path)}" alt="photo">'
    else:
        photo_html = '<div class="header-photo-placeholder"></div>'

    banner_style = ""
    if banner_path:
        banner_style = f' style="--banner-img: url(\'{file_url(banner_path)}\')"'

    # Both languages: merge all into one compact line
    all_parts = contact_parts + basic_parts + intent_parts
    single_line = ' <span class="sep">|</span> '.join(all_parts)
    info_html = f'<div class="header-row">{single_line}</div>'

    return f"""
<div class="header-banner"{banner_style}></div>
<div class="header-photo-wrap">{photo_html}</div>
<div class="header-info">
  <div class="header-name">{name}</div>
  {info_html}
</div>"""


def sec(title):
    """章节标题 + 蓝色分隔线"""
    return f'<div class="section-title">{title}</div><div class="section-divider"></div>'


# ──────────────────────────────────────────────
# 语言检测与多语言标题
# ──────────────────────────────────────────────

def _is_english(data: dict) -> bool:
    """Detect if resume content is primarily English."""
    import unicodedata
    sample = " ".join([
        data.get("header", {}).get("name", ""),
        " ".join(data.get("summary", [])[:1]),
    ])
    chinese_chars = sum(1 for c in sample if unicodedata.category(c) in ('Lo',) and ord(c) > 0x4E00)
    return chinese_chars < 3


SEC_TITLES = {
    "zh": {
        "summary": "个人简介",
        "work": "工作经历",
        "projects": "项目经验",
        "education": "教育经历",
        "skills": "专业技能",
        "extra": "工作以外经历",
        "others": "其他",
        "sub_projects": "项目经验",
        "language_label": "语言：",
        "interests_label": "兴趣爱好：",
    },
    "en": {
        "summary": "Profile",
        "work": "Work Experience",
        "projects": "Project Experience",
        "education": "Education",
        "skills": "Technical Skills",
        "extra": "Extracurricular",
        "others": "Others",
        "sub_projects": "Key Projects",
        "language_label": "Languages: ",
        "interests_label": "Interests: ",
    },
}

_LANG = "zh"  # global, set per document in build_html


def t(key: str) -> str:
    """Return section title in current language."""
    return SEC_TITLES[_LANG][key]


def build_summary_html(summary_list):
    paras = ""
    for i, s in enumerate(summary_list):
        if i == len(summary_list) - 1:
            # 最后一段：粗体斜体（原版样式）
            paras += f'<p><strong><em>{e(s)}</em></strong></p>'
        else:
            paras += f'<p>{e(s)}</p>'
    return f"""
{sec(t('summary'))}
<div class="summary">{paras}</div>"""


def build_responsibilities_html(responsibilities):
    items = ""
    for resp in responsibilities:
        if _LANG == "en":
            items += f'<li class="resp-item"><span class="resp-tag">[{e(resp["tag"])}]</span> {e(resp["content"])}</li>'
        else:
            items += f'<li class="resp-item"><span class="resp-tag">【{e(resp["tag"])}】</span>{e(resp["content"])}</li>'
    return f'<ul class="resp-list">{items}</ul>'


def build_projects_sub_html(projects):
    html = f'<div class="sub-section-title">{t("sub_projects")}</div>'
    sep = ": " if _LANG == "en" else "："
    for proj in projects:
        html += f'<div class="project-item"><span class="project-name">{e(proj["name"])}{sep}</span>{e(proj["description"])}</div>'
    return html


def build_work_html(work_list):
    html = sec(t('work'))
    for job in work_list:
        dept = f'<span class="entry-dept">{e(job.get("department",""))}</span>' if job.get("department") else ""
        date_end = job["date_end"]
        if _LANG == "en" and date_end in ("至今", "到今"):
            date_end = "Present"
        date_str = f'{e(job["date_start"])} - {e(date_end)}'
        html += f"""
<div class="entry">
  <div class="entry-header">
    <span class="entry-company">{e(job["company"])}</span>
    <span class="entry-city">{e(job.get("city",""))}</span>
  </div>
  <div class="entry-sub">
    <span><span class="entry-title">{e(job["title"])}</span>{dept}</span>
    <span class="entry-date">{date_str}</span>
  </div>
  {build_responsibilities_html(job.get("responsibilities", []))}
  {build_projects_sub_html(job["projects"]) if job.get("projects") else ""}
</div>"""
    return html


def build_standalone_projects_html(projects):
    if not projects:
        return ""
    html = sec(t('projects'))
    sep = ": " if _LANG == "en" else "："
    for proj in projects:
        html += f'<div class="project-item"><span class="project-name">{e(proj["name"])}{sep}</span>{e(proj["description"])}</div>'
    return html


def build_education_html(edu_list):
    html = sec(t('education'))
    for edu in edu_list:
        major_str = e(edu["major"])
        if edu.get("duration"):
            major_str += f" - {e(edu['duration'])}"
        major_str += f"&nbsp;&nbsp;{e(edu['degree'])}"
        date_str = f'{e(edu["date_start"])} - {e(edu["date_end"])}'
        highlights_html = ""
        for hl in edu.get("highlights", []):
            if _LANG == "en":
                highlights_html += f'<div class="edu-highlight"><span class="resp-tag">[{e(hl["tag"])}]</span> {e(hl["content"])}</div>'
            else:
                highlights_html += f'<div class="edu-highlight"><span class="resp-tag">【{e(hl["tag"])}】</span>{e(hl["content"])}</div>'
        html += f"""
<div class="entry">
  <div class="entry-header">
    <span class="entry-company">{e(edu["school"])}</span>
    <span class="entry-city">{e(edu.get("city",""))}</span>
  </div>
  <div class="entry-sub">
    <span class="entry-title">{major_str}</span>
    <span class="entry-date">{date_str}</span>
  </div>
  {highlights_html}
</div>"""
    return html


def build_skills_html(skills):
    html = sec(t('skills'))
    sep = ": " if _LANG == "en" else "："
    for sk in skills:
        html += f'<div class="skill-item"><span class="skill-cat">{e(sk["category"])}{sep}</span>{e(sk["content"])}</div>'
    return html


def build_extra_html(extra_list):
    if not extra_list:
        return ""
    html = sec(t('extra'))
    for item in extra_list:
        date_str = f'{e(item["date_start"])} - {e(item["date_end"])}'
        desc_html = "".join(
            f'<div class="extra-desc">{e(d)}</div>'
            for d in item.get("description", [])
        )
        html += f"""
<div class="entry">
  <div class="entry-header">
    <span class="entry-company">{e(item["organization"])}</span>
    <span class="entry-city">{e(item.get("city",""))}</span>
  </div>
  <div class="entry-sub">
    <span class="entry-title">{e(item["role"])}</span>
    <span class="entry-date">{date_str}</span>
  </div>
  {desc_html}
</div>"""
    return html


def build_others_html(others):
    if not others:
        return ""
    html = sec(t('others'))
    if others.get("languages"):
        html += f'<div class="other-item"><span class="other-label">{t("language_label")}</span>{e(others["languages"])}</div>'
    if others.get("interests"):
        html += f'<div class="other-item"><span class="other-label">{t("interests_label")}</span>{e(others["interests"])}</div>'
    return html


def build_html(data: dict, photo_path: str = None, banner_path: str = None) -> str:
    global _LANG
    _LANG = "en" if _is_english(data) else "zh"

    h = data["header"]

    # Resolve photo from meta if not explicitly passed
    if not photo_path:
        photo_path = data.get("meta", {}).get("photo", None)
    # Auto-fallback: look for photo.jpg next to the script
    if not photo_path:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        candidate = os.path.join(script_dir, "photo.jpg")
        if os.path.exists(candidate):
            photo_path = candidate

    # Auto-discover banner image next to script
    if not banner_path:
        script_dir = os.path.dirname(os.path.abspath(__file__))  # already defined above but safe to reuse
        candidate = os.path.join(script_dir, "header_banner.png")
        if os.path.exists(candidate):
            banner_path = candidate

    header_html = build_header_html(h, photo_path, banner_path)

    content_parts = [
        build_summary_html(data.get("summary", [])),
        build_work_html(data.get("work_experience", [])),
        build_standalone_projects_html(data.get("standalone_projects", [])),
        build_education_html(data.get("education", [])),
        build_skills_html(data.get("skills", [])),
        build_extra_html(data.get("extracurricular", [])),
        build_others_html(data.get("others", {})),
    ]

    lang_attr = 'en' if _LANG == 'en' else 'zh-CN'
    body_class = 'lang-en' if _LANG == 'en' else ''
    return f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(h.get('name', 'Resume'))}</title>
<style>
{CSS}
</style>
</head>
<body class="{body_class}">
<div class="page">
{header_html}
<div class="content">
{"".join(content_parts)}
</div>
</div>
</body>
</html>"""


# ──────────────────────────────────────────────
# PDF 后处理：消除右边白边
# ──────────────────────────────────────────────

_BG = (0.9608, 0.9608, 0.9686)   # 原版背景色 #F5F5F7

def _fix_pdf_background(pdf_path: str):
    """使用 pikepdf 在每页最底层绘制全页背景色，消除 Playwright 右侧白边。"""
    if not _PIKEPDF:
        return
    import pikepdf as pk
    r, g, b = _BG
    pdf = pk.open(pdf_path, allow_overwriting_input=True)
    for page in pdf.pages:
        mb = page.MediaBox
        w = float(mb[2])
        h = float(mb[3])
        bg = f"q {r:.4f} {g:.4f} {b:.4f} rg 0 0 {w:.4f} {h:.4f} re f Q\n"
        bg_stream = pdf.make_stream(bg.encode())
        existing = page.get("/Contents")
        if existing is None:
            page["/Contents"] = bg_stream
        elif hasattr(existing, '__iter__') and not isinstance(existing, pk.Stream):
            page["/Contents"] = pk.Array([bg_stream] + list(existing))
        else:
            page["/Contents"] = pk.Array([bg_stream, existing])
    pdf.save(pdf_path)
    pdf.close()


# ──────────────────────────────────────────────
# 主生成函数
# ──────────────────────────────────────────────

def generate_resume(data: dict, output_dir: str = ".") -> tuple:
    meta = data.get("meta", {})
    name     = meta.get("name", data["header"]["name"])
    position = meta.get("target_position", "简历")
    phone    = meta.get("phone", data["header"]["phone"])
    # 清除 Windows 文件名中的非法字符
    import re
    base_name = f"{name} {position} {phone}"
    base_name = re.sub(r'[\\/:*?"<>|]', '_', base_name).strip()

    os.makedirs(output_dir, exist_ok=True)
    html_path = os.path.join(output_dir, base_name + ".html")
    pdf_path  = os.path.join(output_dir, base_name + ".pdf")

    # 生成 HTML
    html_content = build_html(data)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"✓ HTML 已生成：{html_path}")

    # Playwright → PDF
    # A4 at 96dpi = 794px wide; setting viewport to exact A4 width
    # prevents Chromium from adding a right-side white strip
    with sync_playwright() as p:
        browser = p.chromium.launch()
        # Use wider viewport so no scrollbar appears, background fills naturally
        page = browser.new_page(viewport={"width": 810, "height": 1200})
        page.goto(f"file:///{html_path.replace(os.sep, '/')}")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        page.pdf(
            path=pdf_path,
            format="A4",
            margin={"top": "0mm", "bottom": "0mm",
                    "left": "0mm", "right": "0mm"},
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()

    # 后处理：绘制全页背景色消除右边白边
    _fix_pdf_background(pdf_path)

    print(f"✓ PDF 已生成：{pdf_path}")
    return html_path, pdf_path


# ──────────────────────────────────────────────
# 入口
# ──────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：python generate_resume_html.py <resume_data.json> [输出目录]")
        print("示例：python generate_resume_html.py resume_data_sample.json .")
        sys.exit(1)

    json_path = sys.argv[1].strip('"').strip("'")
    out_dir   = sys.argv[2].strip('"').strip("'").rstrip("\\/") if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(json_path))
    if not out_dir:
        out_dir = "."

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    html_out, pdf_out = generate_resume(data, out_dir)
    print("\n✅ 生成完毕")
    print(f"   HTML: {html_out}")
    print(f"   PDF:  {pdf_out}")
