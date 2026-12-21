"""Epoch research tables -> comparable series. Never sum across roles or sites."""

import csv
import gzip
import io
import math
import zipfile
from collections import Counter
from datetime import date

FILES = {
    "companies": "ai_companies.zip",
    "hiring": "frontier_lab_hiring.zip",
    "centers": "data_centers/data_centers.zip",
    "clusters": "gpu_clusters.csv",
    "owners": "ai_chip_owners.zip",
    "users": "ai_chip_users.zip",
    "chips": "ml_hardware.zip",
    "sales": "ai_chip_sales.zip",
    "trade": "ai_chip_trade/ai_chip_trade.zip",
    "components": "ai_chip_components.zip",
    "papers": "ai_research_use_monthly.csv",
    "math": "math_acknowledgment_trends_monthly.csv.gz",
    "poll": "polling/polling_on_ai_usage_nov_2026.csv",
    "safety": "cve/cve_monthly_by_cna.csv",
}
PAGES = dict(
    zip(
        FILES,
        (
            "ai-companies",
            "frontier-lab-hiring",
            "ai-data-centers",
            "gpu_clusters.csv",
            "ai-chip-owners",
            "ai-chip-users",
            "machine-learning-hardware",
            "ai-chip-sales",
            "ai-chip-imports",
            "ai-chip-components",
            "ai-research-use",
            "arxiv",
            "polling/2026-11",
            "cve",
        ),
    )
)
COUNTRIES = {"United States": "United States of America", "Korea, South": "South Korea"}


def validate(series, previous):
    count = 0
    sizes = previous.get("coverage", {})
    for metric in series:
        points = metric["points"]
        if not points or len(points) < 0.9 * sizes.get(metric["id"], 0):
            raise ValueError("Lost series")
        seen = set()
        for name, day, value, details in points:
            date.fromisoformat(day + "-01" if len(day) == 7 else day)
            if not name or not math.isfinite(value) or value < 0 or (metric["unit"] == "%" and value > 100):
                raise ValueError("Invalid point")
            if "low" in details or "high" in details:
                if not float(details["low"]) <= value <= float(details["high"]):
                    raise ValueError("Invalid uncertainty interval")
            if (name, day, value) in seen:
                raise ValueError("Duplicate point")
            seen.add((name, day, value))
            if "lat" in details and not (-90 <= details["lat"] <= 90 and -180 <= details["lon"] <= 180):
                raise ValueError("Invalid coordinates")
        count += len(points)
    if sizes.keys() - {m["id"] for m in series}:
        raise ValueError("Lost metric")
    return count


def normalize(key, raw):
    archive = zipfile.ZipFile(io.BytesIO(raw)) if FILES[key].endswith(".zip") else None
    if archive and b"creativecommons.org/licenses/by/4.0" not in archive.read("README.md"):
        raise ValueError("Review license")

    def table(name=""):
        blob = archive.read(name + ".csv") if archive else raw
        if FILES[key].endswith(".gz"):
            blob = gzip.decompress(blob)
        return csv.DictReader(io.StringIO(blob.decode("utf-8-sig")))

    result = []

    def series(code, title, unit, description, kind="line"):
        points = []
        result.append(dict(id=code, title=title, unit=unit, note=description, kind=kind, points=points))

        def point(name, day, value, **details):
            if value is None or value == "" or not day:
                return
            extra = {k: v for k, v in details.items() if v != "" and v is not None}
            points.append([name, day, float(value), extra])

        return point

    today = date.today().isoformat()
    if key == "companies":
        for code, file, field, title, unit, test, note in [
            (
                "revenue",
                "revenue_reports",
                "Annualized revenue (USD)",
                "年化营收",
                "USD",
                lambda r: (
                    r["Scope"] == "Full company" and r["Annualized revenue type"] == "Annualized run rate"
                ),
                "按报告时点的收入速度折算全年，仅含公司整体。与财年实收和经常性收入有别。",
            ),
            (
                "valuation",
                "funding_rounds",
                "Valuation (post-money)",
                "投后估值",
                "USD",
                lambda r: r["Status"] == "Closed",
                "只计已完成交易，估值按融资交割日排列。",
            ),
            (
                "funding",
                "funding_rounds",
                "Funding (equity)",
                "股权融资",
                "USD",
                lambda r: r["Status"] == "Closed" and "Primary" in r["Type"],
                "单轮一级市场股权融资额，排除债务及未完成交易。",
            ),
            (
                "staff",
                "staff_reports",
                "Staff count",
                "人员规模",
                "人",
                lambda r: r["Type"] == "Full company",
                "公司整体人数，排除单独部门和外包人员口径。",
            ),
            (
                "spend",
                "compute_spend",
                "Total compute spend",
                "年度算力支出",
                "USD",
                lambda r: r["Period type"] == "Year",
                "仅使用上游列出的年度合计，可能包括数据费用。各公司披露范围有差异。",
            ),
            (
                "wau",
                "usage_reports",
                "Active users",
                "周活跃用户",
                "人",
                lambda r: r["Active users time period"] == "Weekly",
                "按产品分别记录，各产品用户可能重叠。",
            ),
        ]:
            add = series(code, title, unit, note)
            for r in table("ai_companies_" + file):
                if test(r) and not r.get("Exclude from graph view"):
                    add(
                        r.get("Product") or r["Company"],
                        r.get("Date") or r.get("Close date"),
                        r[field],
                        org=r["Company"],
                        confidence=r["Confidence"],
                        url=r["Source 1"],
                        report=r["Report date"],
                        source=r.get("Source type") or r.get("Source Type"),
                    )
    elif key == "hiring":
        totals = Counter()
        for r in table("frontier_lab_hiring_open_roles_by_category"):
            totals[r["lab"], r["date"]] += int(r["open_postings"])
        add = series(
            key,
            "在招职位",
            "个",
            "OpenAI 与 Anthropic 官网每天仍开放的岗位数，源数据延迟七天。职位数不等于实际招聘人数。",
        )
        for (lab, day), n in totals.items():
            add(lab, day, n, org=lab)
    elif key == "centers":
        sites = {r["Name"]: r for r in table("data_centers")}
        for code, field, title, unit in [
            ("centers", "H100 equivalents", "数据中心算力", "H100e"),
            ("power", "Power (MW)", "电力容量", "MW"),
        ]:
            add = series(
                code,
                title,
                unit,
                "追踪设施的建设节点估算，排除未来规划。H100e 表示等效算力，不能视作实际卡数。",
            )
            for r in table("data_center_timelines"):
                if r["Date"] > today:
                    continue
                s = sites[r["Data center"]]
                add(
                    s["Name"],
                    r["Date"],
                    r[field],
                    country=COUNTRIES.get(s["Country"], s["Country"]),
                    owner=s["Owner"],
                    users=s["Users"],
                    address=s["Address"],
                    hardware=s["Current chip types"],
                    event=r["Construction status"],
                    url=s["Calculations sheet"],
                )
    elif key == "clusters":
        add = series(
            key,
            "GPU 集群",
            "H100e",
            "按首次运行日标记可唯一识别的集群版本，排除重名及已被替代的记录。扩建可能覆盖既有资源，不与数据中心相加。",
            "scatter",
        )
        records = list(table())
        names = Counter(r["Name"] for r in records)
        for r in records:
            if (
                names[r["Name"]] != 1
                or r["Include in Standard Analysis"] != "True"
                or r["Possible Duplicate"]
                or r["Superseded by"]
            ):
                continue
            location = {}
            if r["latitude"] and r["longitude"]:
                location = dict(lat=float(r["latitude"]), lon=float(r["longitude"]))
            add(
                r["Name"],
                r["First Operational Date"],
                r["H100 equivalents"],
                owner=r["Owner"],
                users=r["Users"],
                hardware=r["Chip type (primary)"],
                quantity=r["Chip quantity (primary)"],
                country=r["Country"],
                confidence=r["Certainty"],
                url=r["Source 1"],
                **location,
            )
    elif key == "users":
        add = series(
            key,
            "算力使用者",
            "H100e",
            "实验室年末可用算力估算中位数，括号范围为第 5 至 95 百分位。与所有权分开统计。",
        )
        for r in table("year_end_by_lab"):
            add(r["Lab"], r["Date"], r["h100e_med"], low=r["h100e_p5"], high=r["h100e_p95"], org=r["Lab"])
    elif key in ("owners", "sales"):
        owner = key == "owners"
        add = series(
            key,
            "算力所有者" if owner else "累计芯片销量",
            "H100e" if owner else "枚",
            ("按所有者和芯片设计商分别估算累计持有量。" if owner else "按设计商估算累计出货量。")
            + "采用中位数及第 5 至 95 百分位，排除未完整季度。",
        )
        for r in table("cumulative_by_designer" if owner else "cumulative_timelines_by_designer"):
            if r["Incomplete"]:
                continue
            maker = r["Chip manufacturer"]
            name = r["Owner"] + " · " + maker if owner else maker
            col = "H100e" if owner else "Number of units"
            add(
                name,
                r["End date"],
                r["Compute estimate in H100e (median)" if owner else col + " (median)"],
                org=r.get("Owner") or maker,
                low=r[col + " (5th percentile)"],
                high=r[col + " (95th percentile)"],
            )
    elif key == "trade":
        add = series(
            key,
            "芯片进口",
            "H100e",
            "按海关记录估算的季度进口算力。排除暂定值和欧盟汇总，目的地不一定是最终使用地。",
        )
        for r in table("by_country"):
            if r["Provisional"] != "No" or r["Country"] == "European Union":
                continue
            year, q = r["Quarter"].split(" Q")
            country = COUNTRIES.get(r["Country"], r["Country"])
            col = "Quarterly compute capacity (H100e)"
            add(
                country,
                year + "-" + str(3 * int(q)).zfill(2),
                r[col],
                country=country,
                low=r[col + " (low)"],
                high=r[col + " (high)"],
            )
    elif key == "components":
        for code, col, title, unit in [
            ("logic", "Logic wafers", "逻辑晶圆", "片"),
            ("cowos", "CoWoS wafers", "CoWoS 封装", "片"),
            ("hbm", "HBM cost (USD)", "HBM 成本", "USD"),
        ]:
            add = series(
                code, title, unit, "按芯片设计商估算的季度需求中位数及第 5 至 95 百分位。仅覆盖上游研究范围。"
            )
            for r in table("quarterly_by_designer"):
                add(
                    r["Designer"],
                    r["End date"],
                    r[col + " (median)"],
                    low=r[col + " (5th percentile)"],
                    high=r[col + " (95th percentile)"],
                )
    elif key == "chips":
        for code, title, unit in [
            ("chips", "张量计算性能", "TFLOP/s"),
            ("efficiency", "理论能效", "GFLOP/s/W"),
        ]:
            add = series(
                code,
                title,
                unit,
                "仅使用 Tensor FP16/BF16 峰值规格。按产品发布日展示，能效以标称 TDP 折算。封装与设备形态有差异，非实测吞吐。",
                "scatter",
            )
            for r in table("ml_hardware"):
                perf = r["Tensor-FP16/BF16 performance (FLOP/s)"]
                if not perf or (code == "efficiency" and not float(r["TDP (W)"] or 0)):
                    continue
                value = float(perf) / (1e12 if code == "chips" else 1e9 * float(r["TDP (W)"]))
                add(
                    r["Hardware name"],
                    r["Release date"],
                    value,
                    org=r["Manufacturer"],
                    kind=r["Type"],
                    tdp=r["TDP (W)"],
                    memory=r["Memory (bytes)"],
                    url=r["Link to datasheet"],
                )
    elif key == "papers":
        add = series(
            key,
            "论文披露 AI 使用",
            "%",
            "arXiv 的数学、物理与统计论文，bioRxiv 的生物学论文。按月计算明确披露使用的比例，实际使用可能更广。",
        )
        fields = dict(math="数学", stat="统计学", physics="物理学", biology="生物学")
        for r in table():
            if not r["subfield"] and int(r["examined"]):
                add(
                    fields[r["field"]],
                    r["period"],
                    100 * int(r["acknowledged"]) / int(r["examined"]),
                    sample=r["examined"],
                    source=r["source"],
                )
    elif key == "math":
        add = series(
            key,
            "数学研究用途",
            "%",
            "arXiv 数学全文样本，按用途披露的论文占全部样本之比。同一篇可涉及多种用途，排除不完整月份。",
        )
        names = dict(
            code_computation="代码与计算",
            substantial_research="实质性研究",
            unspecified="未指明",
            research_assistance="研究辅助",
            formalized="形式化",
            writing="写作",
            lit_review="文献综述",
        )
        for r in table():
            if (r["field"], r["population"], r["metric"], r["is_partial"]) == (
                "math",
                "all",
                "ai_ack_purpose",
                "False",
            ) and int(r["denominator"]):
                add(
                    names[r["category"]],
                    r["period"],
                    100 * int(r["numerator"]) / int(r["denominator"]),
                    sample=r["denominator"],
                )
    elif key == "safety":
        add = series(
            key,
            "漏洞披露",
            "条",
            "CVE 月度披露量，按编号分配机构汇总各严重等级。披露变化无法直接归因于 AI，当月可能尚不完整。",
        )
        totals = Counter()
        for r in table():
            totals[r["cna"], r["month"]] += int(r["count"])
        for (org, month), n in totals.items():
            add(org, month, n)
    elif key == "poll":
        add = series(
            key,
            "美国公众态度",
            "%",
            "2026 年 11 月美国调查全样本加权结果。面对日常生活中 AI 的普及，受访者有何感受？",
            "bar",
        )
        for r in table():
            if r["question"] == "us1_ai_feeling" and r["demographic"] == "full_sample":
                label = {
                    "More excited than concerned": "期待多于担忧",
                    "More concerned than excited": "担忧多于期待",
                    "Equally concerned and excited": "两者相当",
                    "Not sure": "不确定",
                    "No answer": "未回答",
                }
                add(
                    label[r["response"]],
                    "2026-11",
                    r["pct"],
                    low=r["ci_lo"],
                    high=r["ci_hi"],
                    sample=r["n_base"],
                )
    return result
