#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""向 data/layoffs.json 追加当日新增条目（保留既有日期与条目）。"""
import json
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "data", "layoffs.json")
TODAY = "2026-12-06"

NEW_ITEMS = [
    {
        "category": "国内",
        "title": "快手 11 月起新一轮大范围人员优化：主站/海外/安全/商业化，赔偿 N+1 至 N+3",
        "summary": "据新浪科技《BUG》栏目与 i黑马报道，快手自 11 月起启动大范围人员优化，涉及主站、海外、安全、商业化等核心部门，赔偿方案按部门与岗位从 N+1 到 N+3 不等（有员工称 N+3 中的额外两个月实为年终补偿）。有员工按部门缩减规模估算整体优化比例或达 20%，波及 2025/2026 届校招生，「新人没有保护期」；因无岗位名额，部分员工被卡在试用期。11 月 27 日生活服务事业部被撤销并入电商与商业化事业部。背景是经营压力：2026 年 Q3 营收 315.92 亿元同比降 11.1%（2021 年上市以来首次单季同比下滑），经营利润由上年同期盈利 52.99 亿元转为亏损 6.35 亿元，经调整净利润 7.9 亿元同比降 84.2%，而研发开支同比增 41.9% 至 52 亿元、主要投向可灵 AI。比例与赔偿标准均来自员工爆料与媒体转述，快手官方未回应。",
        "source": "新浪科技 / i黑马",
        "url": "https://www.iheima.com/article-405045.html",
        "date": "2026-12-06",
        "tags": ["快手", "互联网大厂", "N+3补偿", "组织调整"],
    },
    {
        "category": "行业观察",
        "title": "Challenger：美国 11 月裁员公告 75,321 人，环比激增 71%，AI 归因 20,992 人",
        "summary": "职业转换机构 Challenger, Gray & Christmas 12 月 3 日发布数据：美国企业 11 月宣布裁员 75,321 人，环比 10 月的 43,994 人增 71%，为 2022 年以来 11 月最高，也是 5 月以来单月最高。归因「市场与经济状况」25,107 人（33%），归因 AI 20,992 人（28%），较 10 月的 1,265 人骤增。关键变化是 AI 裁员的行业结构：消费品 16,807 人（宝洁计划 2030 年前裁减产品供应体系 20%-30% 人员以推进供应链自动化）、医疗健康 7,345 人、科技 6,949 人（同比反而低于去年 12,377 人）、娱乐休闲 6,327 人、保险 5,711 人（该行业单月历史最高）。1-11 月累计公告 692,510 人，同比少 41%，为 2023 年以来最低；但年内 AI 归因累计 142,393 人，同比增 160%。注意口径：统计的是「宣布的计划 + 企业自述原因」，不等于当期实际离职人数。",
        "source": "Challenger, Gray & Christmas",
        "url": "https://pathandpay.com/articles/u-s-job-cut-announcements-jump-71-to-75-321",
        "date": "2026-12-06",
        "tags": ["美国就业", "AI裁员", "Challenger", "宝洁"],
    },
    {
        "category": "全球科技",
        "title": "Skydance 合并后拟裁至多 8000 人，约占华纳兄弟美加员工一半",
        "summary": "据洛杉矶时报 12 月 3 日报道，完成 1110 亿美元合并（10 月 6 日交割）的 Skydance 已向投资人暗示最多裁减 8000 个岗位，接近华纳兄弟美国与加拿大员工的一半，大规模裁员预计在 2027 年初分批落地。公司背负约 800 亿美元债务，目标三年内每年节省 60 亿美元，其中 2027 年约 18 亿美元。具体手段已公开：营销费用砍 20%（省 10 亿美元）、采购与供应商削减 14 亿美元、技术预算削减 35%（通过平台整合与 AI 编程工具）。此前 10 月的自愿离职计划已带来 CBS News、CNN 等岗位流失，「游戏部门 11 月起已开始裁员」。Skydance 发言人称从未向投资人披露裁员目标、报道数字不正确；洛杉矶县经济机会局 8 月报告则估算合并将影响约 4500 个影视岗位、区域经济暴露约 10,360 个岗位年。",
        "source": "Los Angeles Times / Path and Pay",
        "url": "https://pathandpay.com/articles/up-to-8-000-warner-bros-jobs-at-risk-as-skydance-chases-6-billion-in-cuts",
        "date": "2026-12-06",
        "tags": ["Skydance", "华纳兄弟", "并购整合", "AI降本"],
    },
    {
        "category": "全球科技",
        "title": "Cisco 与 LinkedIn 同日提交加州 WARN：合计裁 252 人，跨越至 2027 年生效",
        "summary": "12 月 5 日披露的加州 WARN 文件显示，思科（Cisco）将在湾区裁 182 人（圣何塞 West Tasman Drive 121 人、米尔皮塔斯 McCarthy Blvd 61 人），2027 年 1 月 19 日生效；领英（LinkedIn）将裁 70 人（山景城 41、桑尼维尔 19、旧金山 10），2027 年 7 月 12 日生效。思科 2026 年 5 月已宣布全球裁减约 5%（约 4000 人），资金与人才转向 AI、光通信与网络安全，本次为该区域分批推进的后续；领英 2026 年年中已裁约 875 人。两家均为永久性裁撤，显示现金充裕的科技巨头仍在维持多年期的编制纪律。",
        "source": "加州 WARN 文件 / Mint",
        "url": "https://foundrcfos.com/pulse/linkedin-cisco-plan-252-layoffs-in-california-which-offices-will-be-affected-and-gbnk9",
        "date": "2026-12-05",
        "tags": ["Cisco", "LinkedIn", "WARN", "分批裁员"],
    },
    {
        "category": "全球科技",
        "title": "Scale AI 重组 frontier data 团队，裁撤数十个岗位",
        "summary": "12 月 5 日报道，Meta 投资的 AI 数据标注公司 Scale AI 对 frontier data（前沿数据）团队进行重组，裁撤数十个岗位。该团队负责为大型 AI 实验室改进模型。发言人 Joe Osborne 确认裁员，称重组是为对齐变化的客户需求、更好服务机构与企业的 AI 实验室。此前在 Meta 投资交易完成约一个月后，公司已裁减约 14% 员工。近期公司重心明显转向定制化企业与政府项目（已签约 Mayo Clinic、Simpson Thacher），行业预计其全年营收将突破 10 亿美元。",
        "source": "ClavePrep",
        "url": "https://claveprep.com/news/p/scale-ai-restructures-frontier-data-team-eliminates-dozens-of-roles",
        "date": "2026-12-05",
        "tags": ["Scale AI", "AI数据", "重组"],
    },
    {
        "category": "全球其他",
        "title": "PLAYSTUDIOS 年内第二轮裁员 22%，集中在特拉维夫工作室",
        "summary": "拉斯维加斯手游公司 PLAYSTUDIOS 在 12 月 4 日提交的 8-K 文件中披露将裁减约 22% 的全球员工，主要集中在特拉维夫工作室，属地理性业务整合，计划 2027 年一季度末基本完成，预计产生 1000 万-1300 万美元费用（含 600 万-800 万美元遣散与福利、300 万-400 万美元办公资产减值）。这是公司 2026 年内第二轮大裁员——3 月 10 日已宣布裁减 27%。Q3 营收同比降 15.1% 至 4890 万美元，日活从 220 万降至 170 万，此前两个月关停两个新产品。",
        "source": "SEC 8-K / We Are Las Vegas",
        "url": "https://wearelasvegas.org/news/2026/12/05/playstudios-cuts-22-percent-workforce-second-round",
        "date": "2026-12-05",
        "tags": ["PLAYSTUDIOS", "游戏", "第二轮裁员"],
    },
    {
        "category": "全球其他",
        "title": "12 月 5 日全球快讯：Viant 裁 8%、Teads 裁 17%、芝加哥公校裁近 300 人",
        "summary": "12 月 5 日集中披露的多起裁员：广告科技公司 Viant Technology 宣布裁减 8% 员工，预计产生约 730 万美元成本；Teads Holding 启动成本削减计划，裁减 17% 员工；芝加哥公立学校（CPS）因伊利诺伊州未提供新拨款，将裁减近 300 名员工；佛罗里达州圣彼得堡市候任市长 Charlie Crist 宣布自次年 1 月起冻结市政招聘；印第安纳州 Grant County 因预算压力面临潜在裁员。广告科技与公共部门成为本轮新增的收缩领域。",
        "source": "Nasdaq / ABC7 Chicago / FOX 13",
        "url": "https://layoffsnews.org/news/goldman-sachs-says-data-center-construction-has-added-319000-jobs-against-208000-ai-layoffs",
        "date": "2026-12-05",
        "tags": ["广告科技", "公共部门", "单日快讯"],
    },
    {
        "category": "劳动维权",
        "title": "恒安嘉新承认多月工资未按时发放：股权回购纠纷致银行抽贷超 1.4 亿元",
        "summary": "一封落款恒安嘉新 CEO 办公室的《致全体员工的公开信》在网上流传，公司确认因与机构投资人中移创新产业基金（深圳）的股权回购纠纷，合作银行相继抽贷、断贷、压贷，涉及金额超 1.4 亿元，叠加经济周期与客户付款周期拉长，现金流持续紧张，出现多月工资未能按时发放的情况。此类「欠薪—现金流断裂」信号通常是后续大规模裁员或停工的前置指标，值得作为风险预警跟踪：员工应尽早固定考勤、工资流水与沟通记录，欠薪可依《劳动合同法》第 38 条主张被迫解除并索要经济补偿。",
        "source": "公司公开信 / 今日头条汇总",
        "url": "https://www.toutiao.com/article/7715255884020040255/",
        "date": "2026-12-05",
        "tags": ["欠薪", "现金流", "风险预警"],
    },
]


def main():
    with io.open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    days = data.setdefault("days", [])
    day = next((d for d in days if d.get("date") == TODAY), None)
    if day is None:
        day = {"date": TODAY, "items": []}
        days.insert(0, day)

    existing_urls = {it.get("url") for d in days for it in d.get("items", [])}
    existing_titles = {it.get("title") for d in days for it in d.get("items", [])}

    added = 0
    for item in NEW_ITEMS:
        if item["url"] in existing_urls or item["title"] in existing_titles:
            print("skip duplicate:", item["title"][:30])
            continue
        day["items"].append(item)
        added += 1

    days.sort(key=lambda d: d["date"], reverse=True)
    data["updated"] = TODAY

    with io.open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("added:", added)
    print("days:", [(d["date"], len(d["items"])) for d in days])


if __name__ == "__main__":
    main()
