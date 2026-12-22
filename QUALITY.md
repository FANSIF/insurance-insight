# 中国核心利率数据库 · 首次全库核验

核验日为 2026-12-22（北京时间）。本页记录首次交付，后续以 [逐指标清单](data/manifest.json) 和[工作流日志](https://github.com/FANSIF/insurance-insight/actions/workflows/update-china-rates.yml)为准。各表保留实际日期、来源、网址、UTC 采集时间、单位与核验方式。10 表共 5,753 行，包括从日表选出的 142 行月末值、2,293 行净值区间计算结果和 4 行政策文字，不能将合计行数解释为独立报价数。

## 观察范围

| 表或指标 | 行数 | 首尾日期 | 每序列有记录的月份 | 解释 |
|---|---:|---|---|---|
| [中债日度](data/china_govt_bond_daily.csv) | 2,980 | 2021-01-04 至 2026-12-22 | 72/72 | CGB10、CGB30 各 1,490 个中债发布日，仅纳入中债国债收益率曲线 |
| [中债月末](data/china_govt_bond_monthly.csv) | 142 | 2021-01-29 至 2026-11-30 | 71/71 | 每期取日表最大有效日期。12 月尚未结束 |
| [改革后 LPR](data/china_lpr_history.csv) | 178 | 2019-08-20 至 2026-12-21 | 89/89 | 1年和5年以上各89次，按公布日；改革前旧机制不拼接 |
| [工行整存整取](data/icbc_deposit_history.csv) | 24 | 2015-10-24 至 2025-05-20 | 7/72 | 1、3、5年各8次挂牌，包含窗口前一版。某次调整可能有期限原值不变 |
| [工行个人大额存单](data/icbc_large_cd_history.csv) | 15 | 2022-01-01 起售，12-31 截止 | 各1/72 | 公告六期共15个客群与期限组合，包含1、3、6个月及1、2、3年 |
| [储蓄国债](data/china_savings_bond_history.csv) | 104 | 2021-03-10 至 2026-11-10 | 凭证式23/72、电子式29/72 | P3、P5 各23期，E3、E5 各29期。首日、截止日、批次、付息方式分列 |
| [理财](data/china_wealth_management.csv) | 2,293 | 2022-05-10 至 2026-12-18 | 见下表 | 四只产品分列，无合成行业指数 |
| [普通型研究值](data/insurance_research_history.csv) | 8 | 2025-01-10 至 2026-11-04 | 8/24 | 2025、2026 各四次，按协会实际发布日 |
| [历史监管上限](data/insurance_pricing_history.csv) | 5 | 2013-08-05 至 2024-10-01 | ORD 1/161、DIV 和 UL 各2/161 | 普通型、分红型预定利率和万能型最低保证利率分列，不能当作现行报价 |
| [制度变更](data/insurance_pricing_rules.csv) | 4 | 2013-08-05 至 2025-05-01 | 普通、分红各1/161，万能2/161 | 原文摘录，按实施日，另列网站发布日期 |

日度和月末、LPR 均无缺月。日度月覆盖不能证明每个市场交易日均有报价，未另行与独立交易日历核对。事件表显示自然月观测密度，不等同于采全率。每个指标的无记录月份逐项列于 manifest.json 的 no_observation。图表的同月比较以系列末次记录所在月为基准，取目标月末次观测，显示实际日期。调息、发行、例会不填充，连线仅用于读图。

## 来源与核验

- [中债原表样例](https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/historyQuery?startDate=2021-01-01&endDate=2021-06-30&gjqx=0&qxId=ycqx&locale=cn_ZH)按互不重叠的半年区间读取。要求列名、曲线名称、日期窗口匹配。142 条月末日期和数值全部与日表比对。独立 XPath 回读 2021-01-29 的 3.1786%、3.7391% 和 2026-11-30 的 1.5840%、2.0706%（依次为10、30年）。
- [中国银行 LPR 表](https://www.boc.cn/fimarkets/lilv/fd32/201310/t20131031_2591219.html)与已有 178 条记录按日期、期限逐条比值一致。[全国银行间同业拆借中心](https://www.chinamoney.com.cn/ags/ms/cm-u-bk-currency/LprHis)最近12期共24个值全部一致。携起止日请求曾遇 HTTP 403，部分响应忽略日期只回近一年，因此较早数据标为中国银行历史表核验。
- [工行调整日列表](https://papi.icbc.com.cn/interestRate/deposit/queryRMBDepositDateList?type=CH)返回各版本，逐个日期请求整存整取字段。2024-10-18 三档为 1.1%、1.5%、1.55%，2025-05-20 为 0.95%、1.25%、1.3%，六项复查一致。非网点专属成交价。
- [工行存单页](https://www.icbc.com.cn/page/721854746150600716.html)链接至[六期说明书](https://v.icbc.com.cn/userfiles/Resources/ICBC/grjr/download/2021/grdecd202201.doc)。2022 第一期2年和3年分别25万、30万元，第二期新客均为20万元。销售状态依据公告期限，不推定实际售罄时间。没有找到覆盖其他年份的公开逐期接口，网银入口不提供公开历史产品表。补充途径为工行历期说明书、分行公告及留存产品凭证，需按批次核查客群和区域。
- [财政部债务管理司](https://zwgls.mof.gov.cn/ywgg/index.htm)、[邮储银行](https://www.psbc.com/cn/grfw/tzlc/gz/gzcpfwgg/index.html)和[建设银行](https://www.ccb.com/chn/home/gz_zq/zqcp/gzfxxx/index.shtml)的52份公告。每年3月至11月的发行窗内，2022年[5月](https://www.psbc.com/cn/grfw/tzlc/gz/gzcpfwgg/202205/t20220509_177768.html)及[6月](https://www.psbc.com/cn/grfw/tzlc/gz/gzcpfwgg/202206/t20220609_179242.html)暂停发行。财政部原国库司栏目返回 HTTP 200 但正文称页面已删除，现栏目仅显示最近50页。建行三份公告在云工作区下载成功，Actions 握手或等待响应失败，改为复核[原文条款存档](scripts/archive/ccb.json)，保留原始时间和网页摘要，不能声称 Actions 在线重取成功。
- [协会例会](scripts/research_urls.txt)逐条取普通型预定利率研究值。2026年1、4、7、11月依次为 1.89%、1.93%、1.94%、1.9%。[金发〔2024〕18号](https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectByDocId/data_docId=1175200.json)分别规定普通型9月1日、分红和万能型10月1日生效。审批阈值、准备金评估利率、研究值均不作产品上限。监管总局公开文件列表和单篇 JSON 可用，部分较早分页返回 HTTP 403。尚未取得足以确认2023年及2025年后各轮统一上限和日期的完整原始文件。后续需用监管通知及各险企调价公示分层核对，个别公司停售日期不能推成行业生效日。
- 每次校验的硬阈值为百分数大于 −5 且小于20，日债和 LPR 同序列相邻变化超过1个百分点另报错。日期、指标组合不得重复，月末和 LPR 同指标同月最多一条。当前输出重复键、异常值、重复月均为0。按原始字符串保留精度，研究值单位与政策原文分开。源表核验表示与原始发布内容核对，未暗示所有记录均有两个独立来源。

## 理财统计口径

统一采用[中银理财](https://www.bocwm.cn/html/1//198/201/index.html)份额累计净值。区间变化率为（期末累计净值 ÷ 期初累计净值 − 1）× 100%，保留六位小数。原始净值及起止日均在行内。该指标未年化，不是含分红再投资的总回报，不代表行业平均或投资者实际到账收益。不同产品、份额和区间不合并。

| 产品代码 | 区间数 | 首个起点至末个终点 | 月覆盖 |
|---|---:|---|---|
| CYQ1MA · 1个月最短持有期纯债 | 1,103 | 2022-05-09 至 2026-12-18 | 56/56 |
| CYQ3MA · 3个月最短持有期纯债 | 1,102 | 2022-05-09 至 2026-12-18 | 56/56 |
| WFCZRK02A · 稳富纯债日开2号 | 59 | 2026-09-18 至 2026-12-18 | 4/4 |
| WFZQMBY2528 · 固收增强目标盈封闭式2025年28期 | 29 | 2025-11-13 至 2026-06-03 | 8/8 |

前两只源表各有7个同日同值重复点，日期见清单 identical_source_duplicates。计算前去重，同日异值即报错。封闭式产品前7段保留中国银行披露页来源，已与同一产品管理人接口的两端净值核对。中国理财网季度报告 PDF 链接实测返回 nginx 欢迎页，未取作收益数据。

## 运行方式

仓库根目录安装 Python 3.11、requests、beautifulsoup4、lxml。运行 `python scripts/collect_china_rates.py --full`，再运行 `python scripts/verify.py`。省略 --full 按增量检查，中债重取与近35天相交的半年窗口，LPR、存款和理财比对原表，已收录的公告按网址去重。协会和邮储检索新公告。工行存单、监管文件、理财产品池和其他银行历史链接仍需人工确认后扩充。更新时保留已有记录，值冲突停止发布。校验失败详见运行日志，不修改上次已发布的清单。

既有工作流按周一至周五北京时间19:40调度，非节假日历；支持手动全量复核。工行采用 Go 标准 HTTPS 客户端并验证证书。日志、最近 LPR 交叉检查及清单作为运行附件保存90天。初次接管基线为 49e54e0，原工作流[运行记录](https://github.com/FANSIF/insurance-insight/actions/runs/51063829415)显示成功，但12个时间窗均报 No tables found，只产出 LPR 和清单。原因是所装 AKShare 版本要求紧凑日期。新程序直接读取中债，失败退出非零。修复过程见[工行握手失败](https://github.com/FANSIF/insurance-insight/actions/runs/51064869803)、[首次修复通过](https://github.com/FANSIF/insurance-insight/actions/runs/51065598425)、[建行握手失败](https://github.com/FANSIF/insurance-insight/actions/runs/51066110884)、[建行响应超时](https://github.com/FANSIF/insurance-insight/actions/runs/51066600445)。

[全量工作流 51067296692](https://github.com/FANSIF/insurance-insight/actions/runs/51067296692) 完成采集、检测、上传核验附件及[自动提交 6a22a25](https://github.com/FANSIF/insurance-insight/commit/6a22a25)。新增 6 条储蓄国债、2,286 条理财区间、2 条上限和 4 条制度事件。下载后与独立本地采集的 5,753 行逐字段比对，除采集时间和归档核验标签之外无差异。复跑时变动或新增数据才会写入相应 CSV。
