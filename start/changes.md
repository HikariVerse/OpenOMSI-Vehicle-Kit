# 从两轮生产工程提取了什么

**交接状态**　原版算法来自 K9B R04、R05-A、R06 和创维双批次制作及试驾修订。本轮完成代码提取、接口改造、配套样例与资料编排。早期提取接口、组合安装与引擎兼容性均需在目标工程验证。后续四章的离线核查单列在文末。表中“原用处”描述历史工程，不能作为新接口已通过的证据。

## 代码与出处对照

| 原用处与原文件 | 可带走的实现 | 第三辆车仍须提供 |
|---|---|---|
| 创维 geometry、colours 的整车零件层 | [geometry](../production/geometry.py) 具名刚体、平滑组、面角 UV、环面扫管、倒圆、嵌套局部变换与镜像、图集色块 | 坐标基准、材料名、真实断面 |
| K9B R04 loft、surf、mesh 的车头连续面与图案 | [surfaces](../production/surfaces.py) 四分之一椭圆过渡、差分法线、截面挤出、共面嵌图、阵列 | 有序边界和开孔站点 |
| K9B seatform 和创维 formed_seat | [parts](../production/parts.py) 站表采样、双握孔表面和孔缘翻边，另写扶手、轮胎、窗、门叶、按钮、表盘和灯具样件 | 新轮廓、硬件尺寸、碰撞与 LOD |
| K9B contact、artkit 和创维 art、floor_art、driver_art、weatherkit | [接触阴影](../production/contact.py)、[图集](../production/atlas.py)、[表面](../production/finish.py) | 有效接收区、纹理比例、合法图案和字体 |
| 创维 blender、compile、readouts | [作者层](../production/author.py)、[材质及动画配置](../production/config.py)、[文字与客流装配](../production/interior.py) | 集合、底图、灯组、变量契约、客位清单 |
| K9B R06 meshio 与创维跨批次装配 | [O3D 局部读回](../production/meshio.py)、[写入者审查与增量合并](../production/pipeline.py) | 依赖声明和渲染顺序。指纹与跨批合并接口为新写 |
| 创维 linkage、kinematics、doorcheck、doors | [机构求解](../production/motion.py)、[门控 OSC](../production/doors.py) | 新的销轴、行程、测量机位与开闭时序 |
| 创维 EV、Straps、Service、suspension、axlecheck | [动力与悬架片段](../production/dynamics.py)、[空牌初始化](../production/interior.py) | 车重、传动、气路、供电、轮胎、站序及脚本主循环 |
| K9B R06 eye_check、clearance 与创维 jointscan、swept | [视野剪裁与方向盘包络](../production/clearance.py)、[运动三角面干涉](../production/interference.py) | 允许接触、相机和目标面 |
| K9B R06 roll_resonance 与创维 synthesis、ev_audio、door_audio | [碰撞模态](../production/impact.py)、[合成、声源和配置](../production/sound.py) | 阶次、音色、触发事件、机位与听觉验收 |
| 创维 testbed、crowdcheck、service_lab 和 render_compare | [采集适配](../production/capture.py)、[同机位差分](../production/frames.py)、[启动入口](../tools/lab.py) | 合法运营环境、站位、时刻、车辆和场景 |
| K9B R05-A measure、contrast、diagnose | [时间夹逼与成组比较](../production/performance.py) | 同工况独立运行与测量窗口 |

## 从一个部件开始

[建模](../manual/16-shape.md) → [材质与总装](../manual/17-binding.md) → [机构和控制](../manual/18-systems.md) → [运营与定位](../manual/19-capture.md)。旧的脚本入口、工具校准台与案例号继续可查。新增 [按钮](../examples/component.py)、[门机](../examples/mechanism.py)、[声音](../examples/sound_layers.py) 和[场景表](../examples/scenario.json)均为局部演示。可在 [Agent 流程](../agent/06-workflow.md) 中按阶段取用。

新 Agent 先按目标部件挑工具。例如后门改位，先用 coupling 表列出门洞、翻座、声源、灯具和乘客口，再用同一设计变量分别传给这些生成步骤。保留前轴和驾驶眼点作为不应变化的对照。先做单件再挂回整车，避免一次同时改门位、常量和控制逻辑。

## 私人保留和后续事项

- 两车的母版、原始参考、实车涂装、整车生成程序和装配顺序继续私有。单车截面站表、专属细节布局、完整标定集、语音及商业字库也不随包提供。
- 旧工坊中的私人涂装连帧与完整俯视布局没有纳入公开版。展示使用去标候选和授权范围内的局部记录。旧出处 ID 保留作研究引文，并不提供私人原件下载。
- 第一次独立使用时应优先复核局部样件的 Blender 接口、CFG 槽次、合成可重现性、场景参数和时间步。没有此次运行记录。已有校准台与历史证据对应当时版本。

## 两车 1.1 修订的开发经验

| 旧行为与边界 | 可移植的处理 | 需要重新确认 |
|---|---|---|
| 早期专用 HOF 有自己的字段标记，外来车场可能只给外文 | [原生文字、K++、RD24 分牌解析](../manual/20-signs.md) | 图包方向、角标、字库、牌面 UV 和低帧表现 |
| 多个输入逐帧改写站序 | [按服务区分路序、终点行和手工保持](../manual/21-ibis.md) | 同终点短线、TT 占位与手工接管 |
| 自动补变量的离线执行器掩盖报站漏项 | [逐入口多前缀检查](../tools/service_check.py)和[按键与到站分离](../manual/22-announcements.md) | 实际按键、地图录音、音频通道与覆盖后的安装树 |
| 单独加长会越界，旧扫区遗漏共享位置 | [保持车身约束，重拟合雨刮与雨膜](../manual/23-wipers.md) | 原车轴心、三维净空、雨珠层与雨声 |

本次更新 `tools/selftest.py` 的验收模板计数和测试入口，故同步更新出处 L29 的文件指纹。L29 定位的绕序、面法线与正反例测试内容未改。新增 Y01–Y07 区分项目复核汇总、教学文件和可执行参考实现。
