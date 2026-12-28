# 第三方资源与致谢 · Third-party notices

感谢 openOMSI 开发者和社区提供模拟环境，感谢 Blender 及 Python 生态维护者。感谢两轮开发中提供观察记录、试驾反馈与修复线索的参与者。项目维护者为 HikariVerse。AI Agent 参与了资料归纳、建模编程、脚本整理与文档编写。历史记录保留其证据范围。

[本仓库授权表](LICENSING.md)仅覆盖有权许可的原创内容。本项目是独立社区工具，与车辆制造商、公交运营企业及模拟器项目没有官方隶属或背书关系。车型名称用于研究说明。游戏、第三方插件、原始实拍、字体文件、录音、地图发行包和真实车辆原工程未捆绑。自制校准试验场单列。引擎画面中的地图、文字、标识和其他第三方表达仍归原权利人。历史出处中的文件名、哈希和原项目相对路径是出处线索，不是下载入口。

Independent community work by HikariVerse with AI-assisted engineering and documentation. Thanks to the openOMSI, Blender and Python communities and the contributors of driving feedback. No affiliation or endorsement is implied. The engine, dependencies, trademarks, third-party graphics and fonts remain subject to their own terms. Neither dependency code nor third-party source collections are distributed here. Historical external references identify evidence that may remain private.

## 历史资料

技术复盘源自 K9B 和创维 NJL6108EVF。公开资料仅含局部案例、脱敏数据、有限的展示图、配套校准件和通用实现。复盘内的“公开候选源码”是当时的工程分层记录，不代表两个车辆仓库已经或将要公开。两车完整生产资料继续私有。[实车项目展示图条款](showcase/RIGHTS.md)另列。

## 可选依赖

Python 标准库可使用基本命令。`production` 的部分模块依赖 NumPy、SciPy、Pillow，Numba 可选加速三角形筛查，未随包提供。Blender 内使用 bpy 和 mathutils。依赖版本表记录历史环境，升级后的组合兼容性待核。

## 这次用过的环境

| 工具 | 本机记录 | 什么时候需要 |
|---|---|---|
| openOMSI | 0.3.62 对应本地调查基线，工程声明 AGPL-3.0-only，另见 NOTICE 和安装内文本〔N01〕〔N02〕〔N03〕〔N07〕 | 重新运行校准台和车辆。程序摘要见 [实验证据](evidence/README.md) |
| Blender | 5.2.1 LTS，9e2066aef7ef，Blender 采用 GPL，组件另计 | 后台导出，使用 Blender 内置 `bpy` |
| CPython | 3.13.5 Windows x64，PSF 系列许可。本机发行来自 Anaconda，发行条款另查 | 一般 CLI。只需兼容的自备解释器 |
| Pillow | 11.1.0，元数据 MIT-CMU | 完整图像解码、样件读图 |
| pywin32 | 311，元数据 PSF | Windows 私有桌面窗口测试 |
| NumPy 与 SciPy | 2.1.3、1.15.3，主许可 BSD 3 条款，二进制依赖另计 | 音频指标与脉冲检测 |
| SoundFile | 0.14.0，BSD 3 条款。底层 libsndfile 另核 | 从用户具备使用权限的声源读取采样 |
| Python-Markdown | 3.8，BSD-3-Clause | 仅重新编制离线阅读数据时使用 |
| Playwright | 1.62.0，Apache-2.0，本机 Microsoft Edge 单独提供 | 编制期离线浏览检查，读者不需要 |

以上列本机软件声明、包元数据和用途，未执行第三方许可审计。这里没有捆绑运行时、插件、浏览器或其依赖，也没有使用网络字库和在线分析。打开根目录 `index.html` 可直接阅读，网页内的上游链接需主动点击。移植到另一台设备先比对版本、能力和路径。公开分发前请复核项目所有者要求、素材协议、工具源头及各组件附带的完整版权声明。
