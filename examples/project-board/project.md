---
title: Aurora 发布计划
owner: 产品研发组
cycle: Sprint 08
status: 进行中
---
# Aurora 项目看板
<!-- mddb:section name=summary -->
本周期目标是交付可供内测的工作空间。优先解除 API 限流阻塞，再进行整体体验验收。
<!-- /mddb:section -->
<!-- mddb:table name=tasks pk=id schema="id:int,title:text,owner_id:int,status:text,priority:text,points:int" -->
| id | title | owner_id | status | priority | points |
| --- | --- | --- | --- | --- | --- |
| 1 | 工作空间信息架构 | 1 | DONE | P1 | 3 |
| 2 | 数据导入与错误恢复 | 2 | DOING | P0 | 8 |
| 3 | API 限流问题定位 | 2 | BLOCKED | P0 | 5 |
| 4 | 搜索结果交互验收 | 1 | TODO | P1 | 3 |
| 5 | 发布说明与迁移指南 | 3 | TODO | P2 | 2 |
| 6 | 日志脱敏与归档 | 3 | DONE | P1 | 5 |

<!-- mddb:table name=owners pk=id -->
| id | name | role |
| --- | --- | --- |
| 1 | 小林 | 设计 |
| 2 | 阿川 | 工程 |
| 3 | 明月 | 交付 |

<!-- mddb:list name=release -->
- [x] 范围冻结
- [ ] 内测回归通过
- [ ] 发布说明就绪
