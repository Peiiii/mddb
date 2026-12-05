---
title: 小团队费用报告
period: 2026 年 12 月
currency: CNY
---
# 费用记录
<!-- mddb:section name=summary -->
所有金额均为合成演示数据。按类别查看投入结构，筛选待报销事项并核对发票。
<!-- /mddb:section -->
<!-- mddb:object name=budget format=json -->
```json
{"limit":5000,"categories":{"基础设施":1500,"软件订阅":2000,"办公":1000,"差旅":500}}
```
<!-- mddb:table name=expenses pk=id schema="id:int,date:text,category:text,item:text,amount:real,reimbursed:bool" -->
| id | date | category | item | amount | reimbursed |
| --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-01 | 基础设施 | 云服务器 | 680 | true |
| 2 | 2026-12-01 | 软件订阅 | 设计协作工具 | 320 | true |
| 3 | 2026-12-02 | 办公 | 显示器支架 | 249 | false |
| 4 | 2026-12-03 | 软件订阅 | AI 开发工具 | 980 | false |
| 5 | 2026-12-03 | 基础设施 | 对象存储 | 128.5 | true |
| 6 | 2026-12-04 | 差旅 | 客户走访交通 | 168 | false |
