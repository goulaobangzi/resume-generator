# resume-generator

自动化简历生成工具，从 JSON 数据生成像素级精准的 PDF 简历。

支持**中英文自动检测**，输出效果与原版 PDF 视觉一致。

---

## 效果预览

| 中文简历 | 英文简历 |
|---------|---------|
| 蓝色 Banner + 圆形头像 | 同款排版，专业英文字体 |
| 宋体 + 中文章节标题 | Calibri/Georgia + 英文标题 |
| 【Tag】责任描述格式 | [Tag] responsibility format |

---

## 快速开始

### 方法一：双击运行（推荐）

1. 把简历数据保存为 `resume_data.json`（参考格式见下方）
2. 双击 `生成简历.bat`
3. 在弹出窗口中选择 JSON 文件
4. PDF 自动生成在同目录下

> 支持拖拽 JSON 文件到 `生成简历.bat` 图标上直接生成

### 方法二：命令行

```bash
python generate_resume_html.py resume_data.json [输出目录]
```

---

## 依赖安装

```bash
pip install playwright pikepdf
playwright install chromium
```

---

## JSON 数据格式

完整格式定义见 [`resume_schema.json`](./resume_schema.json)。

示例数据见 [`resume_data_sample.json`](./resume_data_sample.json)。

### 最小示例

```json
{
  "meta": {
    "name": "张三",
    "target_position": "IT负责人",
    "phone": "13800138000"
  },
  "header": {
    "name": "张三",
    "phone": "13800138000",
    "email": "zhangsan@example.com",
    "location": "北京",
    "age": 30,
    "gender": "男",
    "job_status": "在职",
    "target_role": "IT负责人",
    "expected_salary": "25k"
  },
  "summary": [
    "具有X年IT行业经验，擅长系统架构与团队管理。"
  ],
  "work_experience": [
    {
      "company": "某科技有限公司",
      "city": "北京",
      "title": "高级工程师",
      "department": "技术部",
      "date_start": "2020.01",
      "date_end": "至今",
      "responsibilities": [
        {
          "tag": "系统建设",
          "content": "负责公司核心系统架构设计与实施。"
        }
      ]
    }
  ],
  "education": [
    {
      "school": "北京大学",
      "city": "北京",
      "major": "计算机科学与技术",
      "degree": "本科",
      "date_start": "2012.09",
      "date_end": "2016.07"
    }
  ],
  "skills": [
    {
      "category": "操作系统",
      "content": "Windows Server, Linux (CentOS/Ubuntu)"
    }
  ]
}
```

---

## 功能特性

- **自动语言检测**：中文用宋体+中文标题，英文用 Calibri+英文标题
- **紧凑 Header**：单行显示全部基本信息，无冗余字段
- **照片自动加载**：在脚本同目录放 `photo.jpg` 即可，无需 JSON 指定
- **文件名安全**：自动替换 `/\:*?"<>|` 等非法字符
- **PDF 白边修复**：使用 pikepdf 后处理，消除 Playwright 渲染白边
- **批量使用**：可通过命令行批量生成多人简历

---

## 与 LLM 配合使用

1. 将 `resume_schema.json` 提供给 LLM 作为格式要求
2. 让 LLM 根据用户信息生成符合 schema 的 JSON
3. 用本工具将 JSON 渲染为 PDF

---

## 文件说明

| 文件 | 说明 |
|------|------|
| `generate_resume_html.py` | 核心生成脚本 |
| `生成简历.bat` | Windows 双击启动脚本 |
| `resume_schema.json` | JSON Schema（供 LLM 参考） |
| `resume_data_sample.json` | 示例数据 |
| `photo.jpg` | 头像照片（自动使用） |

---

## 技术栈

- **Python 3.10+**
- **Playwright** — HTML → PDF 渲染（Chromium 内核）
- **pikepdf** — PDF 后处理（消除背景白边）
- **字体** — 中文：SimSun/宋体，英文：Calibri/Georgia
