# 合订版阅读路线

[中文版](../README.md) · [English](../README.en.md) · [模块使用经历与增量](changes.md)

## 先读两次开发共同留下的工作流程

**[从实车取证到玩家签收](../agent/06-workflow.md)**　从第一件能导出的试样，到平台差异、一次可证伪的试驾反馈、异常重启与最终交付。新项目可直接取用[开工提示词](../start/prompt.md)，材料按需查阅。

| 创维新增内容 | 建议先看 |
|---|---|
| 量产差异怎样带动模型、座椅与通路 | [两批九入口](../review/05-platform.md) · [联动表](../templates/project/coupling.csv) |
| 驾驶反馈怎么查到实际原因 | [门机、共面、候车与屏幕](../review/06-iteration.md) · [驻车、音效与性能](../review/07-driving.md) |
| 如何自己验证 | [原始数据与三个离线练习](../evidence/evf.md) · [99 条故障](../issues/cases.csv) |
| 工程如何收尾 | [14 存储与恢复](../manual/14-storage.md) · [15 发布与复制补丁](../manual/15-release.md) · [交付表](../templates/project/delivery.csv) |

## 想从哪里开始

| 任务 | 第一份材料 | 做完得到什么 |
|---|---|---|
| 一次性把任务交给新 Agent | [复制开工提示词](../start/prompt.md) | 填车型、参考位置、具体需求三项。交给它整个目录 |
| 了解 K9B 从哪儿走过来 | [四柜与两种底盘](../review/01-origins.md) → [七个入口](../review/02-fleet.md) → [性能与回归](../review/03-diagnosis.md) → [R06 交车和遗留问题](../review/04-release.md) | 每次重做的原因、判据和现在能承诺的范围 |
| 在陌生机器跑通第一条链 | [八个校准练习](../examples/README.md) · [工具命令](../tools/README.md) | 一套自制样件，覆盖几何、信号、输入和轮端对照 |
| 接到一条模糊投诉 | [故障索引](../issues/README.md) · [定位手册](../agent/03-triage.md) | 一个最小区分实验。先查症状和现有证据，再动参数 |
| 管理车型组合、候选与发布 | [记录模板](../templates/README.md) · [81 项验收表](../templates/acceptance.csv) · [交接演练](../start/handoff.md) | 按入口和运行编号留档。未测、失败、未知来源仍可见 |
| 想重算原结论 | [证据与复算](../evidence/README.md) · [图录](../evidence/pictures.md) · [逐条出处](../evidence/catalog.csv) · [组件与授权](../NOTICE.md) | 能分清随书实测、原项目记录、源码推断和还需要谁确认 |

## 只读需要的章节

**运营与雨天**　[20 原文、K++、RD24](../manual/20-signs.md) · [21 IBIS](../manual/21-ibis.md) · [22 报站](../manual/22-announcements.md) · [23 双雨刮与雨膜](../manual/23-wipers.md)

**生产方法**　[16 曲面与零件](../manual/16-shape.md) · [17 材质与总装](../manual/17-binding.md) · [18 车辆系统](../manual/18-systems.md) · [19 实机采集](../manual/19-capture.md)

**建车**　[01 目录与加载](../manual/01-runtime.md) · [02 尺寸与车身](../manual/02-proportions.md) · [03 内饰与程序化建模](../manual/03-cabin.md) · [04 O3D、UV、轴与导入](../manual/04-export.md)

**让车运行**　[05 上电与脚本](../manual/05-script.md) · [06 门阀、互锁和乘客口](../manual/06-doors.md) · [07 电显、仪表与时刻表](../manual/07-displays.md) · [08 动力、制动与驾驶校准](../manual/08-physics.md)

**交车**　[09 声音](../manual/09-sound.md) · [10 雨、灯与动画](../manual/10-environment.md) · [11 涂装和配置](../manual/11-variants.md) · [12 测试与性能](../manual/12-testing.md) · [13 资产来源](../manual/13-provenance.md)

**Agent 当班**　[调查](../agent/01-investigate.md) · [装配](../agent/02-build.md) · [诊断](../agent/03-triage.md) · [跨会话恢复](../agent/04-recovery.md) · [签收](../agent/05-release.md)

## 五分钟试用

从资料根运行。有 CPython 3.11+ 可查资料、建立目录、跑静态测试。只有实际导出、图像判读、音频分析和引擎运行才需对应依赖。下例不启动游戏。

```powershell
python -B -X utf8 tools/verify_kit.py --replay
python -B -X utf8 tools/find.py '车门开了人不上车' --scope case --limit 2
python -B -X utf8 tools/find.py F61 --full
python -B -X utf8 tools/find.py L23 --full
python -B -X utf8 tools/workshop.py doctor
python -B -X utf8 tools/selftest.py
python -B -X utf8 tools/test_transit.py
```

**第一次接手**，只读开工页与调查章，定位环境和目标配置。**第二次回来**，优先读本车 `resume.md`、最新实验和当前差异。搜索输出含相对路径与行号，按需读取局部。问题编号 F，证据编号放在〔〕中，验收编号以 [验收表](../templates/acceptance.csv) 为准。不要把范例的过关记录填进自己车辆的验收表。

## 版本与维护

原工坊以 openOMSI 0.3.62 与 K9B R06 为基准。合订版加入创维 NJL6108EVF 两批车型至 RC1 复制版，后期引擎验证基于 0.3.64。历史阶段另标版本。跨引擎、轮胎、驱动、门机或控制器时，保留验证方法，重新取证参数与兼容性。每个试验写入自己的新目录，已发布车辆、素材、旧包和玩家安装保留原样。

`site/` 只负责网页。维护者在工作副本调整 Markdown、CSV 或图表后，用 Python-Markdown 3.8 执行 `python -B -X utf8 site/build.py`。若本机有 Node.js，构建时会一并检查阅读器脚本语法。没有 Node.js 仍可生成索引，请在浏览器中点开章节、故障链接和来源弹窗。变更随书证据时先核实来源并更新 `evidence/catalog.csv` 对应项；完成审阅后再按 `manifest.json` 原格式更新每个成员的字节数和 SHA-256，执行 `verify_kit.py --replay`。可移植性与审查方法见 [交接演练](../start/handoff.md)。随书校验表只对应本次交接，不能用重新计算的表来证明原版未变。

## 两车 RC 1.1 的复用入口

[逐条报站](../manual/22-announcements.md) · [直臂与雨膜](../manual/23-wipers.md) · [中屏和指针](../manual/24-instruments.md) · [动态车牌](../manual/25-plates.md) · [门检、方向盘与交付顺序](../manual/26-cab-release.md)

执行 `python -B -X utf8 tools/test_handover.py`，参照[教学模型](../examples/handover.py)与[本轮离线证据](../evidence/rc110.json)。早期 `Cursor`、录音分组和门控试验仅作历史对照。验收按 [T65–T81](../templates/acceptance.csv) 分开填写静态、脚本和实机结果。
