# 顾客复购率的分母该怎么算？

[在线切换观察期和市场](https://t0705-314.github.io/RetailCohorts/)　·　[核心 SQL](sql/02_windows.sql)　·　[逐月结果](results/cohorts.csv)　·　[分步 Notebook](analysis.ipynb)　·　[验证记录](https://github.com/T0705-314/RetailCohorts/actions)

一家网店要比较不同月份顾客的复购表现。11 月首次购买的人，到 12 月初还没有完整的 90 天记录。如果把所有人放进分母，得到的数字回答了另一个问题。

**在 4,333 位可识别顾客中，1,814 位已观察到 90 天内复购，占 41.86%。** 只看观察满 90 天的 3,368 位顾客，有 1,523 位复购，占 **45.22%**。两者按未舍入值计算相差 3.35 个百分点。顾客构成同时发生了变化，不能据此推断某项营销活动改善了留存。

![不同观察期的复购率以及满足完整观察期的顾客数](docs/compare.svg)

## 如何用于月报

- **每月固定一套定义。** 首购指记录内首次有效购买。第 1 至第 N 个自然日内，出现另一个有效购买日才算复购。同一人当天多张发票只计一次，样本中有 213 位顾客首日多单。
- **标出还有多少人未满期。** 965 位顾客观察不足 90 天，其中已有 291 位复购。只从分母中剔除这批人会高估复购率，分子也必须一起调整。没有合格顾客的月份返回 NULL。
- **比较复购节奏时固定样本。** 同一批 3,368 人里，首次复购发生在第 1–30 天的有 627 人，第 31–60 天有 541 人，第 61–90 天还有 355 人。可以将首月未复购的顾客随机分组，测试提醒对第 60 天累计复购率的影响。

## 可复查的计算过程

| 步骤 | 检查点 |
|---|---|
| [清洗与购买日](sql/01_purchases.sql) | 541,909 行按互斥原因分类，保留 395,725 行商品，聚合为 18,361 张发票、16,643 个顾客购买日。用 ROW_NUMBER 和 LEAD 找到首购和下次购买 |
| [观察窗口](sql/02_windows.sql) | 从首购日到截止日逐人判断资格。按首次购买发票的国家分为英国和英国以外 |
| [汇总](sql/03_metrics.sql) | 同时输出全部、满期和固定 90 天样本。分组相加后重新计算比率，避免对月度百分比直接求平均 |
| [数据核对](results/line_audit.csv) | 每行归入一个原因。逐项校验人数、窗口单调性、市场合计和发票内日期一致性 |

原始交易只覆盖 2010-12-01 至 2011-12-09。剔除最后一个不完整交易日，以 2011-12-08 为截止日。过滤取消单、非正数量或单价、缺失顾客号及不以五位数字开头的商品码。这个商品码规则可能漏掉特殊商品。退款不追溯冲销原单，指标衡量购买行为。首次出现的顾客可能在记录开始前已经购买过。

## 分步运行

[analysis.ipynb](analysis.ipynb) 已附本地运行结果和参数练习。可以在 Kaggle 添加文末数据集后运行，也可以在本地先执行 `python source.py`，再用安装了 pandas 和 NumPy 的 Jupyter 打开。 笔记本使用 pandas 重新计算核心指标，便于与 SQL 结果交叉核对。

## 复现

使用 Python 3.11+ 和自带的 SQLite 3.25+。在仓库根目录执行，主流程仅使用标准库。

~~~bash
python -m unittest discover -s tests -v
python analyze.py
python report.py
~~~

首次运行从 [Kaggle E-Commerce Data v1](https://www.kaggle.com/datasets/carrie1/ecommerce-data) 读取数据并核验 CSV 的 SHA-256。如果下载受限，可把原版 ZIP 保存为 `data/ecommerce-data.zip`。缓存命中后即可离线运行。只看报告时，直接用浏览器打开 `docs/index.html` 即可。仓库仅保存汇总结果。

**交叉验证来源。** 下载 [UCI 原始工作簿压缩包](https://archive.ics.uci.edu/static/public/352/online+retail.zip)，安装 `python -m pip install -r requirements.txt`，执行 `python verify_uci.py "data/online+retail.zip"`，逐行对照三张结果表。两份数据源的这三张汇总表一致。

公开数据练习，使用 AI 辅助开发与测试。数据原作者为 D. Chen（2015），[Online Retail](https://doi.org/10.24432/C5BW33)，UCI Machine Learning Repository，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目对交易行进行筛选、去重和分组计算。
