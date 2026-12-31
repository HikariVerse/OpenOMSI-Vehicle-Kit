# OpenOMSI Vehicle Kit

**从一张参考照，到一扇能让乘客上车的门。**　[English](README.en.md) · [快速入门](start/README.md) · [完整目录](start/map.md) · [生产源码索引](start/changes.md) · [授权范围](LICENSING.md)

| K9B · 站台上客 | 创维 NJL6108EVF · 第二批 |
|:---:|:---:|
| ![K9B 打开前门停靠在站台，展示车头与近侧车身](showcase/k9b-boarding.jpg) | ![创维第二批右前方视角，可见独立圆灯、后门及窗格](showcase/evf-front.png) |

这是从两轮纯电动公交 Mod 研发中整理的社区工具包。开发者和 AI Agent 可以从中取得 **Blender 程序化建模代码、O3D 工具、OpenOMSI 配置与脚本片段、采集方法和带原始读数的复盘**。整车模型、车辆专属源码、原始参考资料和车包仍由各自项目管理。

> **当前状态**　原方法用于 K9B 和创维项目。第 20–26 章提供开发流程和离线示例。对照[本轮候选记录](evidence/rc110.json)与[早期实验](evidence/service-record.json)，整车渲染与听感仍需试驾。其余提取接口与组合安装仍需单独验证。这里没有可直接运营的整车，也不包含游戏。车辆截图为两轮项目的历史画面，[单独保留权利](showcase/RIGHTS.md)。

**建模与视觉回归**　从[曲面放样、轮端剖面与灯腔](manual/16-shape.md)入手，再用[一扇窗和一个灯位校准材质](manual/17-binding.md)。[第 19 章](manual/19-capture.md)演示如何用 `wheel_residuals` 对齐同侧两轮心，按投影轴距衡量门角、窗柱的偏移，以及用 `measure(..., regions=...)` 比较同机位截图的局部变化。可用 `python -B tools/test_frames.py` 运行[合成数据测试](tools/test_frames.py)，需 NumPy 和 Pillow。

## 从一趟 17 路看懂本次修订

**[按开发顺序走一遍两车更新](manual/26-cab-release.md)**　从入口表到雨夜验收。查切车中屏、门检、方向盘和动态车牌可直接搜索 F95–F99。

打开[双语教学 HOF](examples/lesson-17.hof)，用 `01700` 和 `01` 设线。第二站屏幕显示「一号码头」，录音仍按 `Pier1` 查询。试着把前牌改成首末站、侧牌留 K++、后牌切 RD24，再按一次 Q。哪些值应该变，哪些必须保持，下面的章节分别给出做法和反例。

| 要解决的问题 | 开发手册 | 可执行示例 |
|---|---|---|
| 三块外牌如何混用，为什么车内仍是英文 | [20 原生文字、K++ 和 RD24](manual/20-signs.md) | [查图、控制缝与点阵](examples/signs.py) |
| 手动设线、跟班和校站如何交接 | [21 IBIS](manual/21-ibis.md) | [路序匹配与旧方案对照](examples/service.py) |
| Q、退条、重播、换向或打包后无声 | [22 报站](manual/22-announcements.md) | [逐入口变量检查](tools/service_check.py) |
| 两支雨刮怎样错开，雨滴何时重画 | [23 双雨刮、雨膜和雨声](manual/23-wipers.md) | [间隙和扫区](examples/wipers.py) |
| 重新接管后竖屏变暗，气压针通电跳动 | [24 动态仪表](manual/24-instruments.md) | [首帧重绘与指针](examples/handover.py) |
| 号牌、喷字、侧窗与牌照灯如何同步 | [25 动态车牌](manual/25-plates.md) | [中文省份与车号回退](tools/test_handover.py) |
| 乘客卡门、显隐键遮挡、看镜和叠加包 | [26 驾驶室与交付](manual/26-cab-release.md) | [逐项验收](templates/acceptance.csv) |

在仓库根运行 `python -B -X utf8 tools/test_handover.py` 和 `python -B -X utf8 tools/test_transit.py`，只需 Python 标准库。教学文件留在 `examples`，没有配套地图、音频或图牌。检查自己的图片时另需 Pillow。

## 三种开始方式

| 你的目标 | 第一步 | 接下来 |
|---|---|---|
| 看懂制作过程 | 下载完整仓库，解压后双击 `index.html` | 离线切换车型、查故障、看客流与轮载记录。GitHub 文件预览不会运行工坊 |
| 自己做一个部件 | [扶手与按钮](examples/component.py) · [曲面及座椅](manual/16-shape.md) | [材质和装配](manual/17-binding.md) → [动力、门机与声音](manual/18-systems.md) |
| 让 Agent 接手一辆新车 | 给它完整目录和[三行开工提示词](start/prompt.md) | [第一小时](start/README.md) → [八阶段工作流](agent/06-workflow.md) → [代码选型](start/changes.md) |

## 两辆车留下的技术

| K9B · 从驾驶眼点看 | 创维 · 从驾驶眼点看 |
|:---:|:---:|
| ![K9B 控制台和后视镜画面](showcase/k9b-cab.png) | ![创维宽屏仪表和右侧设备](showcase/evf-cab.png) |
| [七个入口如何复用构件](review/02-fleet.md) · [驾驶与性能排查](review/03-diagnosis.md) | [两批九入口如何联动](review/05-platform.md) · [从试驾反馈到修复](review/06-iteration.md) |

K9B 先解决了网格导出、脚本读回、座舱可视性和性能对照。创维进一步处理了门轴和导槽的机械约束、乘客首帧目标、跨批次装配和长停后的悬架响应。两次开发共同形成了一条工作习惯，**把用户看到的问题转化为能区分原因的最小改动**。

![前后门驱动约束示意，前门导销沿槽移动，后门先向外脱框](evidence/evf/motion.png)

- **门开了，乘客却不动。** 动画开度、通行信号、有效目的地各读一遍。[G223 记录](evidence/evf.md)里，两个工况结束时都无人上车，只有一个曾经吸引六人靠近。
- **显示值正确，屏幕却空白。** [校准台正反例](examples/README.md)将相同变量序列与显示面朝向分开。真实空调屏的[返修前后](review/06-iteration.md)还要对比同机位与斜角。
- **同一路缝，停车久了再过为何不同。** [长停和短停复盘](review/07-driving.md)记录实速、每轮载荷和离地时间。沿用实验方法，车型阈值重新确定。

## 工具如何连接

```text
参考证据 → 尺寸、变体与零件表 → Python 几何 → Blender 作者集合
                                               ↓
独立试验副本 ← 引用与路径审查 ← CFG 与脚本绑定 ← O3D 与材质槽
     ↓
画面 / 变量 / 客流 / 轮载 / 声音 → 归因与修订 → 验收记录与安装包
```

| 任务 | 代码入口 | 技术说明 |
|---|---|---|
| 放样、开孔、扫管与阵列 | [网格](production/geometry.py) · [曲面](production/surfaces.py) · [部件](production/parts.py) | [尺寸](manual/02-proportions.md) · [内饰](manual/03-cabin.md) |
| 贴图和光照 | [图集](production/atlas.py) · [地胶与法线](production/finish.py) · [接触阴影](production/contact.py) | [材质到 CFG](manual/17-binding.md) |
| 导出与装配 | [Blender](tools/blend_export.py) · [O3D 读回](production/meshio.py) · [增量合并](production/pipeline.py) | [坐标与枢轴](manual/04-export.md) |
| 车辆系统 | [门控](production/doors.py) · [动力](production/dynamics.py) · [屏显与乘客](production/interior.py) · [声源](production/sound.py) | [宿主输入与输出](manual/18-systems.md) |
| 采集与定位 | [间隙](production/clearance.py) · [干涉](production/interference.py) · [带客](production/capture.py) · [性能](production/performance.py) | [诊断方法](manual/19-capture.md) |
| 工程管理 | [命令行](tools/README.md) · [模板](templates/README.md) · [签收](tools/handoff.py) | [存储](manual/14-storage.md) · [发布](manual/15-release.md) |

## 五分钟上手

仓库根目录下使用 CPython 3.11 或更高版本。以下三个命令分别检索资料、建立工程目录、生成一套独立的门机代码样例。请用新的输出目录。

```powershell
python -B -X utf8 tools/find.py "车门开了人不上车" --scope case
python -B -X utf8 tools/workshop.py init Study01 ../Study01
python -B -X utf8 examples/mechanism.py ../Door01
```

下面的 Python 示例创建一段弯管，输出内存中的网格面数。需要编辑场景和配置片段时再走 [Blender 样件流程](manual/16-shape.md)。

```python
from production.geometry import Scene
from production.parts import rail

scene = Scene()
post = scene.part("Post", inside=True)
rail(post, "steel", "clamp", [(0, 0, 0), (0, 0, .72), (.3, 0, .72)])
print(post.key, len(post.faces))
```

## 运行条件和边界

K9B 的历史基线为 openOMSI 0.3.62，创维后期为 0.3.64。建模记录使用 Blender 5.2.1 LTS。静态命令多用标准库。专项模块按需使用 NumPy、SciPy、Pillow、SoundFile 和可选的 Numba。独立桌面窗口采集需要 Windows 与 pywin32。详见[依赖和致谢](NOTICE.md)。

```text
26 章技术手册   /   6 章 Agent 指南   /   7 篇双车复盘
99 条故障案例   /   81 项验收条件     /   8 个基础练习
```

[故障库](issues/README.md) · [验收表](templates/acceptance.csv) · [测试证据](evidence/README.md) · [贡献指南](CONTRIBUTING.md) · [本轮增量](start/changes.md)

## 授权与署名

原创代码与代码示例采用 [MIT](LICENSE)。原创文档、技术图、流程图、教学模型和通用教学资产采用 [CC BY 4.0](LICENSE-DOCS.md)。两车实机、渲染与展示图 **All Rights Reserved**，在作者可许可范围内另允许署名并附原项目链接的非商业项目介绍、社区分享和技术交流，禁止冒充原创或暗示官方背书。详见[展示素材声明](showcase/RIGHTS.md)和[逐类授权表](LICENSING.md)。第三方权利保持不变。上述条款不延伸至两车原工程、完整模型或未来发布的车辆模组。
