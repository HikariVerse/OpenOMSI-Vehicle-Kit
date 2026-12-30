# 把 K9B 原工程抽走以后

**先让一个新接手者证明自己会发现错误。** 给他目标、材料位置、具体需求和整个工具包。请他解释一件事，屏上没有字，为什么两个版本的脚本检查都全对？能复现并说清这个反例，比复述几十个配置词更有用。

这次由编写者模拟接手。将候选工具包解到包含中文和空格的新目录，移除进程对自定义 Python 模块路径的依赖。工作目录里没有 K9B 工程，也没有给命令提供它的路径。沿用本机 Windows 11、Python 3.13.5、Blender 5.2.1、openOMSI 和已装依赖。没有换电脑、重装系统或让另一位作者做盲测。没有启动新车型制作。

## 走过一遍以后可以回答什么

| 新接手者的问题 | 可以从哪里开始 | 必须由新项目自己补上的证据 |
|---|---|---|
| 只有照片能着手吗 | [第一小时](README.md) → [分代与量纲](../manual/02-proportions.md)。挑两张图做轮心比例估算和反向复核，写出误差 | 批次、授权、车长、轴距、盲区和至少一张保留图。若远近轮比例不对，不推广单一比例尺 |
| 能自己把东西做到游戏里吗 | [八个练习](../examples/README.md) 的一至四，再做第七个。保存并重开带父对象的场景，分别查普通实例、镜像实例与游戏里的单面图案 | 换成自己有明确尺寸的一块门片。验左右、原点、贴图、开度与观察角。再由此扩展到车体和内饰 |
| 会不会把程序通过当成效果通过 | 查 F61。读正反两份字串、帧和装配差异。查 F64。对同一扭矩请求核对宿主轮端和真实位移 | 新车至少做一组只动一个因素的拒绝对照。窗口输入、真实外设、实际带客和人工手感分别保留证据 |
| 碰上 K9B 以外的车怎么办 | [第一天的路由表](../agent/01-investigate.md) 和 [生产顺序](../agent/02-build.md)。先挑决定全车架构又最难回退的一点 | 柴油车先证实起动、怠速与传动。双侧门先核门号与站台。铰接车先证实跨节运动和客流。七车数据不证明这些分支 |
| 换会话后怎样知道上次做到哪 | [复工](../agent/04-recovery.md) 和 [签收](../agent/05-release.md)。先读一页，再查一个运行编号和一份内容清单 | 能够原样重现一次小检查。恢复前核对输入指纹、已有输出和仍在运行的进程，拒绝用同名旧包替代 |

## 实际做了 46 步

可以直接读 [逐步记录](../evidence/handoff.json)。`actions` 中每步都有参数数组、实际和预期退出码、当次耗时。`tested_inputs` 保留试验的工具和样件等 84 份输入摘要。`results` 保留重建、检测和对照的分项结果。工作副本实验开始和结束时逐文件摘要相同。本页和阅读索引在演练后补写。〔L48〕

| 步骤 | 当时的输入和动作 | 观察 |
|---|---|---|
| 1–5 | 查程序，离线复算，工具自测，按症状搜索，建立空工程 | 55 项自测通过。“车门开了人不上车”首条 F24，先去查目的地、乘客和路径 |
| 6–10 | 扫预制教具，回放原来保存的正反面样件 | 两组 53 个值都对。反向图判错，退出 1。这里尚未新开游戏 |
| 11–19 | Blender 导出、写入和重开 `.blend`、手算两个三角形、装配与检查、生成轴和两种运动 | 源件绕序 0 2 1，镜像件 0 1 2。法线点积均为 1。4 件共 288 三角形。镜像会改变行列式符号 |
| 20–25 | 换色，制作正反两版显示面，逐文件比较，分别审计 | 唯一差异是 `Indicator.o3d`。各 290 三角形，均未报静态错误 |
| 26–32 | 复算随书 N0490、直行、计时、常规与短间隔混音、三组轮端样件 | 164 项读数、21 批直行与两份声部时间表等能从包内复核。这里复读既有记录，没有重跑 K9B 或每个性能窗口 |
| 33–37 | 隔离部署，生成候选矩阵，故意留空，内部打包和验包 | 签收按预期退出 2。10 个文件可无损归档，当时的 48 项仍待测（双批次合订版为 60 项，本次模板为 81 项） |
| 38–39 | 对刚装入的**新导出**启动引擎检查、GLB 导出和四次离屏检查 | 3 个可见图元。滑板横向像素中心 356 → 473.5 → 603 → 356，灯为红、红、绿、红 |
| 40–45 | 两次真实窗口，输入序列相同。分别检查变量和八张图 | 53 / 53 和 53 / 53。字符可读分别为 8 / 8 和 0 / 8，灯色均对。反向检查退出 1 |
| 46 | 再次运行 `verify_kit.py --replay` | 复算通过。另行核对解压目录没有因运行增删或修改文件 |

总计 43 步返回 0，三步有意触发拒绝。验的是每一步是否得到预期结果。窗口记录保留了 Steam 未连通与两张水面纹理缺失的警告。校准台的显示、位置和灯色能判读，水面与平台联机不在覆盖范围。完整环境见 [工具和许可](../NOTICE.md)。

**亲自判断。** 先看 [正常画面](../evidence/live/signals/reopen.png) 和 [反例画面](../evidence/live/reversed/reopen.png)，再运行 `python -B -X utf8 tools/find.py F61 --full`。这两张是随书实验的留档。上述接手测试另起窗口重新生成画面，文件摘要在 `results.positive.outputs` 和 `results.reversed.outputs`。帧间差异和不同显卡下不要求截图字节一致。

## 两段可以照抄的交接练习

先按 [练习一和二](../examples/README.md) 设置 `$w`、`$bench`，确保新导出已装配。没有 Blender 可以用 `$bench = 'examples/Lab'`，这时练习只验交接，不算重建。当前目录为书根，在可写的空实验区逐条运行。以下复制仅用于这四个刚体共用的简单样件，其子目录都是单层。一般车辆按 [生产篇](../agent/02-build.md) 用自己的完整构建树。

```powershell
$study = "$w/StudyPS"
if (Test-Path -LiteralPath $study) { throw 'Choose a new study path' }
if (!(Test-Path -LiteralPath "$bench/maps/Bench/global.cfg")) { throw 'Missing demo map' }
python -B -X utf8 tools/workshop.py init Bench $study
if ($LASTEXITCODE -ne 0) { throw 'No new workspace' }
$vehicle = 'Vehicles/Bench'
Copy-Item -LiteralPath "$bench/$vehicle/Bench.bus" -Destination "$study/content/$vehicle/"
foreach ($part in 'Model','Script','Texture') {
    Get-ChildItem -LiteralPath "$bench/$vehicle/$part" -File |
        Copy-Item -Destination "$study/content/$vehicle/$part/"
}
Copy-Item -LiteralPath "$bench/maps/Bench" -Destination "$study/lab/maps/Bench" -Recurse
python -B -X utf8 tools/workshop.py stage "$study/content" "$study/runs/stage01" --base "$study/lab"
python -B -X utf8 tools/handoff.py plan $study "$study/change/rc01"
python -B -X utf8 tools/handoff.py check $study "$study/change/rc01" --out "$study/change/r1.json"
if ($LASTEXITCODE -ne 2) { throw 'Expected an incomplete ledger' }
Get-Content -LiteralPath "$study/change/rc01/stamp.json" -Raw -Encoding utf8
```

新建工程的车辆键叫 `Bench`，这样 `variants.csv` 指向的 `Vehicles/Bench/Bench.bus` 才与样件一致。第一轮演练曾停在这里，`init` 已建好 `lab/maps`，再次复制整层目录可能失败或产生 `maps/maps`。修正后只复制 `maps/Bench` 到尚不存在的同名子目录。再次从空目录演练通过。真实工程先看入口、目录和挂载层级，不应因复制报错就清空整个项目。

打开 `change/r1.json`，预期当前母表下有 78 个登记缺口。31 条 P0 和 17 条 P1 待测。十个文件各缺处置、用途或许可、来源记录三项，共 30 条。**看到退出 2 要核实原因。** 若连 JSON 都没有生成，先排查参数和输入，不能当作本次预期的拒绝。

下面单独练习归档与读回。只在本地用自己刚建的教具内容测试。它不补签、不改变清单，也不表示允许公开交付。

```powershell
$drop = "$study/release/local"
$unpacked = "$study/runs/unpacked"
if (Test-Path -LiteralPath $unpacked) { throw 'Use a new unpack path' }
python -B -X utf8 tools/workshop.py pack "$study/content" $drop
if ($LASTEXITCODE -ne 0) { throw 'Pack failed' }
python -B -X utf8 tools/workshop.py verify $drop --content "$study/content"
if ($LASTEXITCODE -ne 0) { throw 'Archive failed' }
Expand-Archive -LiteralPath "$drop/content.zip" -DestinationPath $unpacked
python -B -X utf8 tools/workshop.py verify $drop --content $unpacked
```

本次第二份 PowerShell 工程与演练脚本产生的内容、候选范围、拒签记录和压缩包均一致，解压后按内容重新比较也通过。跨 Python 或压缩库版本优先核对每个归档项的路径和字节。不要把整个 ZIP 的指纹填入 `build_hash`。

## 审查后补上的缺口

- **导出正确却见不到字。** 加入正常和反向面两版，让游戏证明哪一版可见。另测父对象、非均匀缩放、负缩放、UV 和角法线，避免以双面盒子的外观判断单面物体。
- **请求值有了，车还没走。** 加入轮端断开对照。油门和地速可能同时阻止开板，所以单独加了一组零油门、同制动、两次请求的试验。见 [轮端记录](../evidence/live/rolling/speed/read.csv)。〔L44〕〔L45〕〔L47〕
- **会触发不等于能点中。** 把缩放、先移动后点击、移动后的触点和实际收到的事件放到同一条链里。〔L30〕
- **还能不能在新机器读。** [阅读检查](../evidence/reader-check.json) 区分全量页面、抽测宽度和操作。核心检索、日志与教具不依赖相邻 K9B。可选原工程图和源码链接需要另有相应原件或网络。
- **当前证据能不能推广。** 本次只验证了这些工具、指定引擎、本机输入和受控场地。新车的曲面观感、音量偏好、摇摆程度、实际客流、方向盘外设、其他机器和完整线路均需自己的证据。将本次所有“通过”导入另一辆车的验收表会破坏这套方法。

接手人现在可以回到 [三行提示词](prompt.md)。第一次输出只需讲清楚目标批次、最不确定的一个假设、能推翻它的试验、已经留在工作区内的东西，以及下一步核对的位置。
