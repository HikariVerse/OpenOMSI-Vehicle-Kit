# 让机构、乘客与声源使用同一个状态

## 双内摆门与塞拉门

![门叶、槽和摇臂的运动关系](../evidence/evf/motion.png)

K9B 留下的要点是把固定与运动刚体分开。创维的前门还要同时满足曲臂定长和导销沿直槽滑行。后门则有两个阶段，滚轮只随脱框摆动，随后门叶的底槽从滚轮上滑过。原车返修见[中途穿模](../review/06-iteration.md)。

```powershell
python -B -X utf8 examples/mechanism.py ../Door01
```

[局部算例](../examples/mechanism.py)提供虚构的门轴与行程。输出包含 OSC 片段、常量曲线、变量清单和销轴误差表。没有车身、完整脚本入口和乘客模型。先把轮廓测量换成自己的一组。

1. [Linkage](../production/motion.py) 在横向 x 与朝各自门柱的 b 平面上求解。开门角用度。当前分支要求固定轴 b 大于门扇销 b。根号或反余弦越界时重查机构。两叶镜像时，平移与旋转轴分别确定符号。
2. 前门平移与摇臂共用采样节点。后摇臂用 `1−(1−q)²` 在接近伸直处增加采样。`residual` 用有限精度插值回算，pin、slot 和 roller 的误差用米。`guide_b` 和 `roller_b` 是位置，分别与有效槽端及滚轮半径比较。
3. 影片中缝在像素平面只动了半程，未必转了半个角。传给 `profile` 的 `screen(q)` 应为固定机位单调投影。开门取从零到一，关门从一到零，各自从第零秒起。停靠端先移除测量过冲。低开度的投影差很小，原实现放弃该处噪声，保留零点，靠单调三次插值控制加速度。
4. [控制器](../production/doors.py)反转时用当前开度查询另一条反函数，再推进时间。门灯、气阀和蜂鸣分别读状态计时。紧急卸压、间隙保持、占用反开和坡板互锁各有条件。`tone_counts=(0,0)` 表示不截断脉冲次数。两门分别触发 `kit_door_f_beep` 和 `kit_door_r_beep`，可共用一份样本。
5. [实际导出面](../production/interference.py)用包围盒树筛选，再查两面法线、九个边叉积和六个共面轴。旧包围盒试验容易误报，离散姿态又可能漏掉两个采样点之间的干涉。近接区域加密，并保留最差面号。

```python
from production.meshio import O3D
from production.config import axes
from production.interference import sweep
def collisions(leaf,hood,record,rig):
    travel=(rig.values(0,i/800) for i in range(801))
    yield from sweep(O3D(leaf).triangles(),O3D(hood).triangles(),
                     axes(record),[],travel,tolerance=.0001)
```

这里 record 必须使用 `rig.values` 返回的变量。允许密封搭接需自行分组，薄膜与无面积三角不得当成封闭碰撞体。R54 离散比较未检出部分组合穿面，G216 前后仍通过目视修了门槛漏光和顶缝。没有命中不能替代机位检查。

## 接线表

把宏并入自有 OSC。`{init}` 调用空牌初始化，`{frame}` 按下表顺序接入。`bindings` 可列出寄存器和触发，`audit_owners` 检查多个文件同时写入同名局部变量，字符串与数字分开。它们不检查运行分支、曲线栈和声明顺序。

| 模块 | 读取或提供 | 输出与边界 |
|---|---|---|
| 自己的控制器 | 时间步、驻车、气压、电源、SOC、接触状态 | `kit_dt` 非负并限步，`kit_speed` 为对地速度绝对值，`kit_still` 同看车轮与地速。自己实现 READY 和挡位 |
| `kit_doors` | `kit_still`、`kit_air2`、`elec_busbar_main`、入口和出口 Busy、Req。启用坡板后另供 busy 和 moving | 对应两对门叶 0/1、2/3，以及首个入口与出口。`kit_doorlock` 参与制动。与气路共写需列明所有者 |
| `kit_propulsion` | 挡位 −1/0/1、有效速比、踏板曲线、`kit_soc`、`kit_air1/2`、`kit_emergency`、`kit_hold`、`kit_launch`、`kit_cut_force`、`kit_cut_f/r` 和 `kit_drive_kmh` | 返回常量与 OSC 两段。轮矩 Nm，轴制动力 N。直接写轮端的车型勿叠加旧传动脚本。速度保护与防滑由宿主车型提供 |
| `kit_suspension` | 两桥左右悬架行程，气簧增益、静沉米数、防倾系数由车型给出 | 同向压缩不加防倾项，单侧悬空时限幅收零。`factors` 接收两列毫米位移，与脚本的倍率逐轮比较 |
| `kit_energy`、`kit_straps` | 净功率 kW、时间步、纵横向加速度 | 小电量积累到 Wh 再刷新 SOC，初始化须与 initial 相同。吊环按阻尼摆积分，变量是弧度，接动画时换算为度 |

[动力实现](../production/dynamics.py)保留了电机恒扭矩到恒功率、油门上升与回落分离、回收受低速及电量限制、摩擦补足和后桥卸载。原参数没有通用适用性。G256–258 显示短停通过后仍要按相同过缝实速比较长停，见[原始数据解读](../evidence/evf.md)。

## 同一个入口有三层状态

[客室装配](../production/interior.py)的 `Cabin.point` 返回点号。入口至过道使用单向链，主过道双向，支线至出口单向。`place` 的翻座追加可用与占用变量。`emit` 的 driver 是 x、y、z、座高、朝角五元组。输出路径和客室两份配置后交给 [walk](../tools/walk.py)。

门动画、`PAX_Entry0_Open`、对外目的地是三种独立状态。`EMPTY_SERVICE` 在首帧置空索引，接受明确设牌事件。它不含时刻表切换和 HOF 数据。车内电显熄灭并不能清除乘客读到的目标。选牌后清空、退出班次再手选都要按时间顺序记录。

## 把结构声和电气声分开

[声层样例](../examples/sound_layers.py)调用 [K9B 模态碰撞](../production/impact.py)和[创维电机、压电与气路](../production/sound.py)。依赖 NumPy、SciPy。无第三方录音、TTS 或车包音频。

```powershell
python -B -X utf8 examples/sound_layers.py ../Sounds01
```

四秒电机层要求阶次频率乘四为整数，调制保持闭合，宽带噪声另做首尾交叉。短促的扣锁由钢件与塑料件错时响应。`Bank` 记录生成配方、峰值、RMS 和文件摘要。`Mix` 只对列入 running 的连续层应用增益。示例只接了部分后门事件，完整车还需接两门、开闭端点、车内外声场、转速和负载。声源位置用本车坐标，簧载补偿只加一次。后续试听流程见[声音手册](09-sound.md)。
