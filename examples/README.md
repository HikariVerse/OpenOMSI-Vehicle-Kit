# 动手做一块会拒绝请求的滑板

这套教具把车辆中最常出错的连接拆开。顺序可以跳。没有游戏先做练习一和四的读回，有 Blender 可重建模型，有本机程序再起场。它有 `.bus` 入口和两个声明轴，为了经过真实车辆加载器。**基础版没有驾驶动力、制动或乘客服务逻辑。只有练习八在独立副本接通低速输出。请勿用于运营或并进发行包。**

## 练习一 · 不装游戏也能判断对错

命令都在工具包根执行。用新的同级目录。Windows 建议逐行核对退出码，有意失败的步骤单独运行。依赖看 [工具表](../tools/README.md)。

```powershell
$w = '../PanelLab'
python -B -X utf8 tools/audit.py examples/Lab --prefix bench_ --out "$w/a1"
python -B -X utf8 tools/observe.py evidence/live/signals/variables.csv examples/signals/rules.csv
python -B -X utf8 tools/check_panel.py evidence/live/signals
```

第一条从 [入口](Lab/Vehicles/Bench/Bench.bus) 经 [模型配置](Lab/Vehicles/Bench/Model/panel.cfg) 找到刚体 Rig、滑板 Slide 和两盏占同一位置的灯，再串到 [脚本](Lab/Vehicles/Bench/Script/panel.osc) 和贴图。4 个 O3D，288 个三角形，只有一张底图。`[visible]` 让同一时刻仅有一盏可见。第二条对照预置读数。第三条需 Pillow，核 8 张实机图，各 7 字、每字 5 × 7 点，加一盏灯。后两条来自练习四的增强版。**回放历史材料也能检查判据，不能替新环境签字。**

```powershell
python -B -X utf8 tools/observe.py evidence/live/reversed/variables.csv examples/signals/rules.csv
python -B -X utf8 tools/check_panel.py evidence/live/reversed
```

预期前者仍然 53 项全对，后者退出 1，8 张都读不到字符。先看两份 `check.json` 的 `input.files` 再猜原因。〔L23〕〔L24〕

## 练习二 · 从 Blender 开始重建

替换程序路径。没有 Blender 时直接设 `$bench = 'examples/Lab'`，跳到练习三。Blender 的 `-b` 和 `--factory-startup` 让这一过程在独立后台进程运行。只运行审核过的脚本，勿在交互式未保存场景内执行 `--fixture`。

```powershell
$blender = (Get-Command blender.exe).Source
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/blend_export.py -- --fixture --out "$w/export"
python -B -X utf8 tools/mount.py examples/Lab "$w/export" Bench "$w/mounted" --replace examples/bench-replace.json
$bench = "$w/mounted/tree"
python -B -X utf8 tools/audit.py $bench --prefix bench_ --decode --out "$w/a2"
```

`make_fixture` 通过 24 个六面体制作零件。每面两个三角形，每角独立 UV，Z 向上。刻度、三个短条、偏置的窗和把手用于识别反向与镜像。`mount` 按报告检查新文件，再对旧的 4 个 O3D 和 1 张色卡逐项核对替换白名单。新输出目录的 `assembly.json` 有 5 项来源和整树摘要。`--decode` 需 Pillow。若 Blender 版本或序列化影响文件摘要，先比位置、角点与槽再看实机。**不可为了消除冲突自动生成一份“全部批准”的清单。** 〔L20〕〔L21〕

## 练习三 · 从真实引擎拿到证据

```powershell
$engine = (Get-Command openomsi.exe).Source
python -B -X utf8 tools/workshop.py doctor --engine $engine
python -B -X utf8 tools/lab.py bench --exe $engine --lab $bench --out "$w/b1"
python -B -X utf8 tools/confirm.py "$w/b1"
```

第一次可能因冷缓存较慢。`b1/check/report.json` 应通过，`preview/readback.glb` 只有 3 个有效图元。依次看 `locked`、`half`、`arrived`、`reset` 下的 `frame.png`。断电先按应不动，红灯保持到滑板抵达，绿灯后复位退回。看 [实测中心与判据](../manual/12-testing.md)。若 `bench` 未完成，禁止拿缺图目录作基线。

下面需要 Windows 和 pywin32。`--warm-from` 是**可删的加速选项**，仅在同一本机程序和后端已产生匹配管线缓存时使用。冷起场可先去掉该段，同时加大 `--delay` 和 `--seconds`，让最后一个动作之后还留足写图和退出时间。禁止把缓存打进车辆包。

```powershell
python -B -X utf8 tools/lab.py session --exe $engine --lab $bench --seconds 22 --delay 12 --perf --warm-from "$w/b1" --out "$w/w1"
python -B -X utf8 tools/confirm.py "$w/b1" --window "$w/w1"
```

这次 [输入在一场里连续执行](cues.json)。6 项读数依次为目标 0、位置在途中、到位 1、供电 0、位置 0、到位 0。看 `session/result.json`、`variables.csv`、三张图和 `warnings.txt`。`confirm` 校验窗口读数和文件存在，像素识别用的是离屏四图，仍需看窗口图是否符合动作。〔L01〕〔L19〕

## 练习四 · 日志正确，眼睛却不同意

```powershell
python -B -X utf8 tools/signals.py "$w/good"
python -B -X utf8 tools/signals.py "$w/bad" --reverse-indicator
python -B -X utf8 tools/workshop.py diff "$w/good" "$w/bad" "$w/pair"
python -B -X utf8 tools/audit.py "$w/good" --prefix bench_ --out "$w/a3"
python -B -X utf8 tools/audit.py "$w/bad" --prefix bench_ --out "$w/a4"
```

两边各 5 项、290 面。只改 `Model/Indicator.o3d` 的两个三角形绕序。`signals.py` 向教具追加单面屏和一个自画的点阵字库，替换控制脚本。先按 [控制逻辑](signals/control.osc) 和 [曲线](signals/map.txt) 预测，再看 [预置判据](signals/rules.csv)。

| 次序 | 输入和应有的变化 |
|---|---|
| OFF → AUX | 断电时请求就绪和运动都拒绝，拒绝计数 2。上电后仍不可输出 |
| RUN | 在原位允许就绪，需求 0.75。由 (0.5,20) 与 (1,100) 插值到 60，绿灯，屏显 `RUN-060` |
| LCK | 一接受移动请求即撤许可，输出回 0。到位不自动恢复。回程中仍不放行 |
| PAX | 回程模拟占用，触发再开，忙碌中再次请求被拒绝，计数 3。占用解除仍要明确请求回程 |
| RUN → OFF | 原位、就绪且无占用才恢复许可。卸载只撤输出，复位断电才撤就绪 |

这次绿灯表示输出许可，基础教具绿灯表示行程到位。`PAX` 是注入的布尔占用，和地图乘客无关。脚本的断电回程、状态机、量纲、供电策略都只服务于教具。真实客门应按独立的气路、手动隔离和防夹条件处理，见 [门控](../manual/06-doors.md)。

```powershell
python -B -X utf8 tools/lab.py session --exe $engine --lab "$w/good" --seconds 26 --delay 12 --warm-from "$w/b1" --cues examples/signals/cues.json --out "$w/g1"
python -B -X utf8 tools/check_panel.py "$w/g1"
python -B -X utf8 tools/lab.py session --exe $engine --lab "$w/bad" --seconds 26 --delay 12 --warm-from "$w/b1" --cues examples/signals/cues.json --out "$w/g2"
python -B -X utf8 tools/observe.py "$w/g2/session/variables.csv" examples/signals/rules.csv
python -B -X utf8 tools/check_panel.py "$w/g2"
```

仅最后一行预期非零。另一路离屏验证可对两个目录分别 `capture --seconds 1 --triggers 'bench_on@0.05,bench_arm@0.2,bench_load@0.35'`。原图见 [正确](../evidence/live/signals/static.png) 和 [反例](../evidence/live/reversed/static.png)。本版本、固定镜头、默认剔除条件下，错误样件的许可灯还在，屏却是空的。字形算法按这个机位取格心五点多数表决，另抽灯色，不验证色彩还原或所有文字清晰度。换机位、引擎和比例先重标。〔L23〕〔L24〕〔L25〕〔L26〕〔L27〕〔L28〕

## 练习五 · 鼠标是否真的点到了移动件

```powershell
python -B -X utf8 tools/lab.py session --exe $engine --lab $bench --seconds 26 --delay 12 --warm-from "$w/b1" --cues examples/clicks.json --pixel-scale 1.25 --out "$w/m1"
python -B -X utf8 tools/observe.py "$w/m1/session/variables.csv" examples/clicks.csv
```

把 1.25 换成**该窗口所在显示器的实际缩放倍率**，100% 用 1。`OMSI_INPUT` 的 `move` 接受逻辑像素。`click` 单独发出，使用当前位置。不要在 `click` 之后附坐标。按原始 960 × 540 图上的像素先移动，稍后按下，等一帧以上再读数。例如 (345,305) 在本机写成 (276,244)。改变机位、视场和窗口尺寸需要重新取点。读 `session/recipe.json` 确认具体注入值。〔E43〕

检查 `session/result.json` 的 `mouse_events` 应顺次命中 `bench_request → bench_on → bench_request → bench_on → bench_request → bench_request → bench_reset`。第一次点滑板因无电被拒。第二次点底板供电，第三次滑板右移。第四次点原位置只碰到底板，目标仍为 1。第五次点右侧滑板才回程。第六次再开，第七次点可见绿灯复位。脚本 [12 项读数](clicks.csv) 与事件序列都要查。系统 125% 而直接送屏幕坐标时，只命中了 6 次底板，还有一次没点到。纠正后 7 次全中。窗口注入不证明真实鼠标与方向盘外设的手感。〔L30〕〔L31〕〔L32〕〔L33〕

## 练习六 · 换轴和换装

```powershell
$events = 'bench_on@0.05,bench_request@0.15'
foreach ($part in @('hinge','rise','paint')) {
    python -B -X utf8 tools/lesson.py $part --out "$w/$part"
    if ($LASTEXITCODE -ne 0) { throw $part }
}
foreach ($part in @('hinge','rise')) {
    python -B -X utf8 tools/lab.py capture --exe $engine --lab "$w/$part" --seconds 1 --triggers $events --warm-from "$w/b1" --out "$w/shot-$part"
    if ($LASTEXITCODE -ne 0) { throw $part }
}
foreach ($style in @('Citrus','Harbour')) {
    python -B -X utf8 tools/lab.py capture --exe $engine --lab "$w/paint" --seconds 1 --triggers $events --paint $style --warm-from "$w/b1" --out "$w/shot-$style"
    if ($LASTEXITCODE -ne 0) { throw $style }
}
```

1. `rise` 用 [竖向规格](rise.json) 替代水平行程。板顶部向上约 55 像素。`hinge` 先 [绕自身 +Y 转 45°](hinge.json)，再照常向右，窗仍在左上，把手转至右下。交换两段动画会绕错误的位置转。用 `jig` 单独核轴，再判断叠加。〔L06〕
2. `paint` 同时设置一张替换底图和一个选装标记。`Citrus` 到位是橙板一盏绿灯，`Harbour` 到位是蓝板两盏绿灯。额外一盏由 `[setvar] bench_band` 控制，最右灯才跟行程。只变色说明选装状态、初始化或显隐链仍有问题。〔L15〕〔L16〕〔L17〕

## 练习七 · 真正保存再打开一个 .blend

练习二从脚本生成后在同一进程里导出。现在把制作和导出分开，用两个子集合对象共用一份倾斜三角形网格。它们继承父级位移，第二个对象另外沿 X 镜像。两者都有非均匀缩放。文件由随书脚本新建，无外部模型依赖。需要 Blender。〔L40〕〔L41〕

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/pose_scene.py -- "$w/slope.blend"
& $blender -b --factory-startup --disable-autoexec "$w/slope.blend" --python-exit-code 1 -P tools/blend_export.py -- --collection Probe --out "$w/poses"
python -B -X utf8 examples/read_pose.py "$w/poses"
```

在世界坐标看正向件，三点为 (−.6,1.5,.8)、(−.1,1.5,.8)、(−.35,1.55,1.1)。边向量的叉积为 (0,−.15,.025)。写成 XZY 后，单位法线应为 `(0,1,−6) / √37`。镜像件对称，法线仍相同。第一角 UV 应从 (.25,.75) 变为 (.25,.25)。`read_pose.py` 直接用已知布局读这两个新文件，不调用导出器。正向索引 0、2、1，镜像 0、1、2，两份法线与盘上叉积归一后点积都为 1。若只看包围盒，这种错误很容易漏掉。这个固定偏移读法只适用于本练习，任意成品应先调 `o3d.scan`。这里仅检查依赖名，不挂载贴图。

## 练习八 · 踩下踏板，为什么没有运动

一个调试技巧是把计算结果和交给宿主的结果分开记。我们在同一个校准台的**两个副本**接上后驱、踏板、轮侧制动力与滑板互锁。第二份只改一行，让最终写入的 `M_Wheel` 总为 0。脚本、输入和断点见 [控制层](rolling/power.osc)、[组装器](rolling/make.py)、[判据](rolling/check.py)。这个练习只在封闭测试地面上运行，没有方向盘、变速、完整停车系统、乘客或真实车身。没有新增车型。〔L42〕〔L43〕

无游戏时只需执行第一行。再往下需要匹配的 Windows 环境、引擎和练习三的缓存，冷热启动差异见上。两次运行串行进行。`--cut-output` 是刻意失败的例子，不要带到自己的工程。

```powershell
python -B -X utf8 examples/rolling/check.py evidence/live/rolling/connected evidence/live/rolling/cut
python -B -X utf8 examples/rolling/make.py "$w/power"
python -B -X utf8 examples/rolling/make.py "$w/cut" --cut-output
python -B -X utf8 tools/workshop.py diff "$w/power/lab" "$w/cut/lab" "$w/wheel_diff"
python -B -X utf8 tools/audit.py "$w/power/lab" --prefix bench_ --out "$w/wheel_scan"
python -B -X utf8 tools/lab.py session --exe $engine --lab "$w/power/lab" --seconds 27 --delay 12 --warm-from "$w/b1" --out "$w/power/run" --cues "$w/power/sequence.json"
python -B -X utf8 tools/lab.py session --exe $engine --lab "$w/cut/lab" --seconds 27 --delay 12 --warm-from "$w/b1" --out "$w/cut/run" --cues "$w/cut/sequence.json"
python -B -X utf8 tools/road.py extract "$w/power/run" "$w/power/read.csv"
python -B -X utf8 tools/road.py extract "$w/cut/run" "$w/cut/read.csv"
python -B -X utf8 examples/rolling/check.py "$w/power/run" "$w/cut/run"
```

先读 [正常组](../evidence/live/rolling/connected/read.csv) 和 [断开组](../evidence/live/rolling/cut/read.csv)。每组同一批次采 14 项和位置，共 25 批。表中秒数是输入计划。〔L44〕〔L45〕〔L46〕

| 时刻 | 观察和推理 |
|---|---|
| 0.65 | 未上电申请就绪被拒。供电后才允许就绪。`bench_rejects` 不是拒绝次数的唯一证据，必须对得上触发时刻 |
| 2.65 | 滑板已全开，两组油门都到 0.85，许可和扭矩请求均为 0。保持制动每侧 4375 N。若贸然提高最大转矩，车还是不动 |
| 4.65 | 滑板回到零位，许可才恢复。判断开命令的同一帧要立即撤销，不能等到下一帧有了位移 |
| 7.15 | 两组需求都是 0.85 × 7200 = 6120 N·m。正常组给到后桥、地速 7.38 km/h，断开组写 0、地速 0。此时又请求开板，两组均因非零踏板可被拒绝，不能单独据此声称速度互锁已经验证 |
| 9.65 | 制动 0.7，已采左右对角的制动力都是 8750 N，扭矩为 0。要证明四侧都收到，还应在扩展输入中再读两侧 |
| 12.65 | 正常组相对首点沿 Y 前进 10.030 m，断开组位移小于 0.001 m。两者都停稳、断电。整个地面试验的最大采样地速分别为 11.879 和 0 km/h |

**换车时保留这条诊断链。** 计算值尚未起来，先查许可、目标、插值和复位。计算值已有，找最后一个写入者。交给宿主的扭矩正确，核查制动、驱动轴、接地、轮径与坡度。样件的 7200、12500、18、0.35 都是人为设定的教学量，不能当作新车标定。`check.py` 检查文件差异范围、请求传递、拒动、运动和停车。阈值是根据本次采样建立的回归条件，需结合 `changes.diff` 检查是否确实只动了一行。没有从短跑估算百公里加速或制动距离。

### 有两个条件都能拒绝，怎样单测一个

7.15 秒那行同时有速度和油门。为判断是否真的读了地速，第三次保持**同一脚本**，只加两次请求。在刹停过程中 10.05 秒发一次，11.35 秒停稳后再发。另存 [实测表](../evidence/live/rolling/speed/read.csv)。〔L47〕

| 计划读数 | 油门 / 制动 | 地速 km/h | 拒绝累计 | 目标 / 行程 | 牵引许可 |
|---|---|---|---|---|---|
| 10.15 | 0 / 1 | 2.184 | 3 | 0 / 0 | 1 |
| 11.15 | 0 / 1 | 0 | 3 | 0 / 0 | 1 |
| 11.65 | 0 / 1 | 0 | 3 | 1 / 0.45 | 0 |

移动时计数增加而目标不动。停稳不自动开板，再按才开。此处“许可”只表示舱盖与供电允许，制动仍会在下一层切除输出。两次均保持制动，不能借此声称行驶中会不会误给扭矩已在全部状态下测完。换机时先看采样时车是否仍在移动，若已经停住，提前第一条请求并同步移动采样和判据。

```powershell
python -B -X utf8 examples/rolling/check.py evidence/live/rolling/connected evidence/live/rolling/cut --speed evidence/live/rolling/speed
python -B -X utf8 examples/rolling/make.py "$w/speed" --isolate-speed
python -B -X utf8 tools/lab.py session --exe $engine --lab "$w/speed/lab" --seconds 27 --delay 12 --warm-from "$w/b1" --out "$w/speed/run" --cues "$w/speed/sequence.json"
python -B -X utf8 examples/rolling/check.py "$w/power/run" "$w/cut/run" --speed "$w/speed/run"
```

## 离开教具

保留试验方法，另起本车的 [第一份自有装配](../agent/02-build.md)。用自己的尺寸、轴、输入、许可、电气、客流和打包契约逐个替换假设。`examples/k9b-r06-*` 与 `r06-straight.json` 供 [证据复核](../evidence/README.md)，依赖原 R06 和相应场地。教具和新车都不能直接执行这些旧车输入。

## 独立的运营与雨刮练习

[教学 17 路](lesson-17.hof) 有双向站表、中文主行、英文副行和供核对的 T7。它不进入校准台或车辆目录。按 [三面电显](../manual/20-signs.md) → [IBIS](../manual/21-ibis.md) → [报站](../manual/22-announcements.md) 追踪 `Pier1`，再按[雨刮修复](../manual/23-wipers.md) 检验一个重叠点。四组练习独立于前面的八个基础练习。仓库根执行 `python -B -X utf8 tools/test_transit.py`，不需要车辆、游戏或图片。

## 跟着一条原始记录走

在仓库根运行 `python -B -X utf8 tools/test_handover.py`。读 [Entries](handover.py) 的 `frame` 和 `panel`，观察同帧双触发与静退后的锁存。早期 `service.py` 的物理站校正、录音分组和短间隔过滤仅作对照。`Display` 只判断何时重建屏面。
