#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""向 data/layoffs.json 追加当日新增条目（保留既有日期与条目）。"""
import json
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "data", "layoffs.json")
TODAY = "2026-12-15"

NEW_ITEMS = [
    {
        "category": "全球科技",
        "title": "Coin Master 开发商 Moon Active 年内第三轮裁员约 200 人，全年累计约 365 人",
        "summary": "据 IT时代网 12 月 15 日消息，以色列手游公司 Moon Active（《Coin Master》开发商）将裁减约 200 名员工，约占员工总数一成，为今年第三轮裁员（1 月裁约 110 岗、6 月裁 55 人），全年累计约 365 人。此轮裁员发生在公司预计营收创历史新高之际——公司称 2026 年将是营收创纪录之年、明年有望再破纪录，同时以「科技行业快速变化与竞争加剧」为由调整组织架构、精简运营、集中资源于战略领域与核心增长点。受影响办公地点尚未明确；公司总部位于以色列，在乌克兰基辅设有大型研发中心，罗马尼亚与立陶宛亦有办公室。Moon Active 2024 年营收超 20 亿美元，Coin Master 累计玩家消费已突破 60 亿美元。",
        "source": "IT时代网 / 腾讯新闻",
        "url": "https://news.qq.com/rain/a/20261215A01GQ800",
        "date": "2026-12-15",
        "tags": ["Moon Active", "Coin Master", "游戏", "第三轮裁员"],
    },
    {
        "category": "全球科技",
        "title": "Meta 暂停超级智能实验室（MSL）招聘并考虑 AI 团队裁员，六个月内第四次重组",
        "summary": "据华尔街见闻报道，Meta 上周内部备忘录显示将 AI 部门超级智能实验室（MSL）重组为四个独立团队（汪滔领导的 TBD 部门、传统 FAIR 实验室、Friedman 负责的产品与应用研究团队、MSL 基础设施团队），为六个月内第四次重大调整。本周五备忘录显示 Meta 已「暂时暂停所有 MSL 团队招聘，关键业务岗位除外」，以规划 2026 年人员增长；另据媒体，Meta 正考虑对 AI 团队进行裁员，TBD 已不再积极开发旗舰 Llama Behemoth 的公开发布版本（因表现不如预期）。28 岁的汪滔作为扎克伯格 140 亿美元投资 Scale 交易的一部分被挖角，负责监督 Meta 所有 AI 工作；多位内部人士称扎克伯格存在「微观管理」并在超级智能时间表上产生分歧，Meta 否认。重组也使首席 AI 科学家 Yann LeCun 等资深领导者被边缘化。",
        "source": "华尔街见闻",
        "url": "https://wallstreetcn.com/life-and-art/articles/cn/3754578",
        "date": "2026-12-15",
        "tags": ["Meta", "AI裁员", "超级智能实验室", "暂停招聘"],
    },
    {
        "category": "全球科技",
        "title": "甲骨文裁员后火速招「AI 前线部署工程师」，全年科技业近 196 家裁员约 12 万人",
        "summary": "据新浪新闻 12 月 15 日汇总，甲骨文（Oracle）全业务线落地 AI 造成人员缩减，本次裁员伴随约 18 亿美元重组开支，公司将节省的人力成本战略性转向 AI 基础设施（为 OpenAI、Meta 等构建 AI 专属数据中心）。 steps 调整后重点招聘能进驻客户现场的「前线部署工程师」，直接协助客户部署 AI 系统。公司高管 Mike Sicilia 称裁员前会评估员工能否培训转岗、哪些职能可自动化。引用 Layoffs.fyi 数据：今年迄今已有 196 家科技企业裁员，累计裁撤近 12 万人；完成 AI 人才结构转型的企业客户 AI 项目交付周期平均缩短 40%。亚马逊高管亦表态要打造「精益精简」组织，多轮裁员与未来一年 2000 亿美元 AI 投入并行。",
        "source": "新浪新闻",
        "url": "https://news.sina.cn/bignews/opinion/2026-12-15/detail-inkeemcr2595642.d.html",
        "date": "2026-12-15",
        "tags": ["甲骨文", "AI前线部署工程师", "AI裁员", "重组"],
    },
    {
        "category": "全球其他",
        "title": "Lululemon 退出鞋类业务大改组，俄勒冈裁 53 人（近六成为鞋类岗）",
        "summary": "加拿大运动服饰零售商 Lululemon 在 CEO Heidi O'Neill（前 Nike 高管，9 月上任）主导下放弃鞋类业务并实施全面重组，重新评估产品组合、组织架构与门店规模以扭转销售下滑。12 月 8 日提交的俄勒冈州 WARN 通知显示，计划永久裁减 53 名与波特兰 Store Support Center 相关的员工及向该地汇报的远程员工；TheStreet 分析其中至少 31 人（近 60%）职位明确与鞋类相关，涵盖高管、设计、研究、材料开发、产品测试、商品与行政等层级。裁员定于 2027 年 2 月 7 日至 21 日进行，员工无工会代表、无「顶替权」，遣散细节未披露。",
        "source": "Meridian / TheStreet",
        "url": "https://meridian.news/p/5158108254227005765",
        "date": "2026-12-15",
        "tags": ["Lululemon", "鞋类业务", "WARN", "零售"],
    },
    {
        "category": "行业观察",
        "title": "AI 攻破休闲游戏：海外多家休闲大厂「降本增效」裁员，收入未崩照裁",
        "summary": "据 GameLook 12 月报道，AI 工具链显著提升休闲游戏产能：巨量引擎案例显示传统 4 人团队 30 天完成的休闲游戏 Demo 接入 AI 后缩短至 3-4 天；2026 年上半年微信与抖音合计 2680 万条投放素材中 AI 素材占比已达 46%，三七互娱《生存33天》AI 素材产量占比 41%、世界观故事类素材制作周期从 8 天压缩到 2 天。海外休闲大厂借 AI 推进「从臃肿变精干」的裁员，而国内 80% 以上为 30 人以下的精简团队，无大规模裁撤空间。腾讯同期加注买量：12 月 10 日上架 8 个游戏买量相关岗位，拟在广州组建 15-30 人 AIGC 视频产能中心，要求「人均每周原创视频 15-20 条」。作者观点：AI 本身不裁人，裁人的永远是算账的人。",
        "source": "GameLook 游戏大观",
        "url": "http://www.gamelook.com.cn/2026/12/608625",
        "date": "2026-12-15",
        "tags": ["休闲游戏", "AI降本增效", "三七互娱", "腾讯"],
    },
    {
        "category": "全球其他",
        "title": "美国本周 WARN 裁员 2434 人 / 23 份通知：BEST Crowd 716 人、iQor 536 人居前",
        "summary": "据 NextChapter Jobs 统计，过去七天美国企业向 15 个州发出 23 份裁员通知，涉及 2434 人（前一周为 59 份、4743 人，环比明显回落）。最大单笔：BEST Crowd Management 在阿拉巴马州伯明翰裁 716 人（12-08）、iQor 在北卡罗来纳州裁 536 人（12-10）、Wantable 在威斯康星州裁 196 人（12-09）、Genera Energy 等在田纳西州裁 177 人。分行业看，专业服务与咨询（621 人）、能源与公用事业（299 人）、零售与电商（196 人）居前。WARN 通知按企业提交日统计，各州公布有延迟，近期数据仍可能上修。",
        "source": "NextChapter Jobs / Layoff Alerts",
        "url": "https://launchyournextchapter.com/layoffs/this-week",
        "date": "2026-12-15",
        "tags": ["美国就业", "WARN", "单周统计", "BEST Crowd"],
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
            print("skip duplicate:", item["title"][:40])
            continue
        day["items"].append(item)
        existing_urls.add(item["url"])
        existing_titles.add(item["title"])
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
