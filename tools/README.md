# 从一个命令到一份可信结果

这些是小型、可拆开的命令行工具。首选从 [校准台](../examples/README.md) 跑通一次，再用 [自己的工程](../agent/02-build.md)。命令在**工具包根目录**执行。`$project`、`$engine`、`$blender` 替换为你自己的独立工程、可信程序和 Blender。示例里的 `../Study01`、`../ToolsLab` 都用新目录，不能直接指向游戏安装、旧成果或包内部。路径带空格时保留引号。交互式逐行运行，失败不要继续把该轮当合格输入。

## 新的生产接口

[源码对照表](../start/changes.md)按历史作业说明输入与输出。启动器新增 [capture --scenario](../manual/19-capture.md)，仅按显式场景启用，沿用无人默认值的模式仍按下文使用。新接口本轮未验证。

## 合订版 · 空间、复算和覆盖验证

在工具包根目录运行，示例目录替换成自己解压好的路径。三个工具只读取输入，均使用 Python 标准库。

```powershell
python -B -X utf8 tools/project_space.py ../Study01
python -B -X utf8 tools/evf_replay.py
python -B -X utf8 tools/overlay_check.py ../Player/Install ../Personal/Install ../BrandPack/Install
```

`project_space` 统计项目逻辑字节，跳过树内链接与连接点。`evf_replay` 重算[随书测量](../evidence/evf.md)，不运行引擎。`overlay_check` 要求三个不同、互不嵌套的根，两个整包都要有 .bus。检查完整路径集与 SHA-256、差异层多余或缺失及正反覆盖。`changed_audio` 单列声音差异，是否允许差异由项目决定。退出 0 表示完全符合，1 为覆盖不等或非最小补丁，2 为输入错误。只验证普通文件，未模拟用户改动、安装权限、实际游戏加载和压缩包提取行为。另见[发布手册](../manual/15-release.md)。

## 安装与判读

| 想做什么 | 必要项 | 对应文件 |
|---|---|---|
| 浏览、读报告、查证据 | 支持现代 JS 的本地浏览器，或 Markdown 阅读器 | 根目录 index.html，免网络 |
| 生成目录、比对、扫描、归档、读 CSV 和 JSON、查问题 | CPython ≥ 3.11，建议 3.13。只用标准库 | workshop、mount、audit、o3d、jig、walk、find、observe、trace、road、mix、handoff、signals、lesson、selftest、verify_kit |
| 完整解码图片与读取截图 | 加 Pillow | audit --decode、confirm、check_panel |
| 导出 Blender 集合 | Blender 内置 Python，实测 5.2.1 LTS | blend_export 会导入同目录 o3d |
| 本机游戏读回 | 匹配参数的 openOMSI 程序、渲染设备、合法内容目录。窗口模式另需 Windows 交互登录和 pywin32 | lab、private_run |
| 音频分析 | NumPy、SciPy、SoundFile 和可用的 libsndfile | soundcheck |

只对需要的功能安装依赖，使用独立环境和获准的软件源。下列可选命令为安装示意，安装前核对所在平台与包来源。核验环境和许可证记录见 [NOTICE](../NOTICE.md)。不必安装旧 Blender 插件、Rust 编译工具或网页开发依赖。

```powershell
python -B -X utf8 tools/workshop.py doctor
python -m venv ../ToolsLab/env
$py = '../ToolsLab/env/Scripts/python.exe'
& $py -m pip install Pillow pywin32
& $py -m pip install numpy scipy soundfile
& $py -B -X utf8 tools/workshop.py doctor --engine $engine --blender $blender
& $py -B -X utf8 tools/selftest.py
```

后续 `python` 可替换为 `& $py`。不用可选功能时只需第一行和 `python -B -X utf8 tools/selftest.py`。`doctor` 不执行外部程序，只报告系统、解释器、可发现的模块、程序存在性和摘要。模块存在不保证动态库能加载。`selftest` 建新临时夹具、主动破坏若干副本、检查工具能否发现。需要能创建和回收临时文件的目录，受限环境可给本进程单设可写 `TEMP` 和 `TMP`。不启动 Blender 或游戏。

**通用退出约定。** 0 仅说明本工具检查的条件满足。参数错误一般为 2，非预期结构、权限、文件损坏可能抛异常并退出 1。`audit` 和 `handoff` 对未核项另有约定。用 `python -B -X utf8 tools/文件名.py --help`，有子命令时再加 `子命令 --help`。`o3d` 和 `private_run` 为库。`blend_export` 在 Blender 的 `--` 后接 `--help`。调用工具时以文件所在位置导入配套模块，保留 `tools` 和同级目录。调试读取自己的可信文件。标记和目录检查仅防误写，没有隔离未知程序的能力。

## 先验证交接件

```powershell
python -B -X utf8 tools/verify_kit.py --replay
python -B -X utf8 examples/rolling/check.py evidence/live/rolling/connected evidence/live/rolling/cut --speed evidence/live/rolling/speed
```

`verify_kit.py` 只用标准库。先核对根清单的所有文件、尺寸、摘要、内部来源、章节、验收与链接，缺少或多出文件会报错。清单自己和 `__pycache__` 除外。加 `--replay` 复算问答排名、变量、原始计时、声部和直线位置，读取截图摘要和现有判断。**实际像素重读**请执行练习一的两条 `check_panel`。若另有本机原工程与游戏，在第一行末尾加 `--project 你的工程根 --engine-root 你的安装根`，只比对登记文件。加 `--replay` 和 `--project` 还会重新核对七个 R06 入口与客流图。默认跳过外部原件。摘要验证交付件是否一致，无法单独证明来源。

练习七另附 Blender 源场景生成器和针对该场景两个三角形的独立读回器。练习八的 `make.py` 生成低速实验，`check.py` 核查匹配的两组或三组采样。第一项需要 Blender，第二项读现有记录只用标准库。驱动力与舱盖互锁的教学值、试验组和限制在 [练习页](../examples/README.md) 中。〔L40〕〔L41〕〔L43〕〔L46〕

## 找知识与建工程

```powershell
python -B -X utf8 tools/find.py '车轻飘' --scope case --limit 3
python -B -X utf8 tools/find.py F24 --full
python -B -X utf8 tools/find.py E43 --json
python -B -X utf8 tools/find.py '制动' --scope manual --limit 2
$project = '../Study01'
python -B -X utf8 tools/workshop.py init Study01 $project
```

`find` 读取标题分段、案例、验收与来源表，支持编号和中文近似词，返回相对路径与行号，`--full` 读段落，`--json` 供程序取用。没结果退出 1，扩大词或去掉范围。`init` 从 [模板](../templates/README.md) 展开 2–40 位简单键，以 ASCII 字母开头，再用字母、数字、连字符或下划线。它只铺骨架，不会凭空生成车辆。已初始化就从 `resume.md` 继续。

## 从 Blender 到新内容树

```powershell
$u = '../ToolsLab'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/blend_export.py -- --fixture --out "$u/export"
python -B -X utf8 tools/mount.py examples/Lab "$u/export" Bench "$u/assembly" --replace examples/bench-replace.json
python -B -X utf8 tools/jig.py examples/pivot.json --out "$u/axis"
```

- **blend_export.py**　教具模式重建四个对象。生产模式去掉 `--fixture`，在 `--python-exit-code` 前加审核过的 `.blend` 路径，在末尾加 `--collection EXPORT`。后台逐个处理集合及子集合的 mesh，包括不想导出的隐藏物体也可能进入清单，先清点。量纲按米，单位比例为 1。活动 UV，单底图或 `kit_texture`，简单 ASCII 文件名，求值时一物一文件。没有骨骼权重、程序化材质烘焙、动画曲线、自动遮挡裁剪或游戏配置翻译。生产底图要自己提供。本机实际导出和挂载见〔M21〕〔L20〕〔L21〕。
- **o3d.py**　Python 模块。`scan(Path(...))` 返回 `version, vertices, triangles, materials, used_slots, raw_bounds, matrix` 等。`write(path, verts, faces, slots)` 接收每顶点八个数、每三角三个零基索引和一个材质号、每槽 `(文件名, 11 个数)`。普通短索引 v7，XZY、UV 已转，`from_blender` 只用于未转顺序的三角。固定矩阵和边界看 [导出手册](../manual/04-export.md)。有意拒绝未覆盖的格式。直接调用库只传新路径。〔M22〕
- **mount.py**　`base batch vehicle out` 四个参数分别是含入口和作者配置的母树、未改动导出目录、车辆目录键和新输出。按 `batch.json` 和 O3D 读回核对，检查漏底图、多出文件、大小写与重名。冲突时退出，需人工核实后显式给 `--replace`，文件按相对路径映射到**原有**文件摘要。生成 `tree` 和 `assembly.json`，不会自动把新对象插进 CFG。上例是带标记的试验副本。发行树不能带地图和标记。
- **jig.py**　输入 `kind` 为 `rot` 或 `trans`，再给驱动变量、枢轴、方向、见证点、增益和样本。输出 `motion.cfg` 和 `witness.csv`。正角为设计右手角，刚体坐标米、角度度。只采样一个点的一段变换。全车碰撞与父子组合要另查。〔M23〕〔M24〕〔M25〕
- **lesson.py**　`rise | hinge | paint --out 新目录` 创建试验树，分别为平动、转后平动、换色与选装。**signals.py** 输入新目录，生成点阵字体、字面和脚本。`--reverse-indicator` 刻意制造错误。详见 [完整可跑操作](../examples/README.md)。

## 引用链与静态检查

```powershell
python -B -X utf8 tools/audit.py examples/Lab --prefix bench_ --out "$u/scan"
python -B -X utf8 tools/audit.py examples/Lab --bus Vehicles/Bench/Bench.bus --encoding utf-8-sig --decode --out "$u/decode"
```

`root` 是含 `Vehicles` 的内容根，默认遍历 `Vehicles/*/*.bus`。不在车辆文件夹内直接执行。每车一份编号 JSON，一份 `summary.json`。`ERROR` 退出 1，只有 `REVIEW` 时 2，两者皆无才 0。2 也可能是用法错误，需看有无汇总表。`line` 从 1 开始，0 表示整个文件。不同年代的文本先辨各自编码，同一次扫描按指定编码读取。不要把整个旧包批量转码。

| 初步看什么 | 输出与典型行动 |
|---|---|
| 入口、引用路径、脚本计数 | `edges` 追文件，`findings` 找首个真正断边。检查实际加载目录与覆盖优先级。`OUTSIDE` 先核外部依赖 |
| 脚本和输入 | 检查局部块闭合、宏、曲线、常量、声明顺序风险等。`--prefix` 只把指定前缀的未声明数值和串提升为错误。宿主注入、脚本栈和真实键位另验 |
| 模型和材质 | `mesh_occurrences` 保留重复出现，`meshes` 按文件。`triangles_all_entries` 包含互斥分支，`triangles_unique_files` 是被读到的唯一文件。都不等于当前帧提交量 |
| 底图、字体与选装 | 解析部分图片头。加 `--decode` 让 Pillow 读图。`MATL_MATCH` 查同名槽和次序。`SIZE_OR_ALPHA` 再看原 alpha 的实际范围。`FONT_DEPENDENCY` 查目标字体 |
| 动画、声源和乘客 | 检查部分参数、变量、文件与路径点。`DISCONNECTED` 用图检查反证。门区和服务逻辑须实机观察 |

**不覆盖的地方。** 这是按行取常见参数的保守检查。连挂另开入口，AI、特殊材质、动态落图、别名查找、旧继承、路径方向和脚本真实执行不保证覆盖。`external_candidates` 逐项和宿主核对。图像解码失败也可能是工具不支持。实际 R06 七车复核每车 1 个通道提示，见〔L18〕。F61 的两份样件静态均零报错，仍有一份从正面完全看不见文字。

### 进一步检查单节车的客位

```powershell
python -B -X utf8 tools/walk.py examples/aisle/flow.cfg examples/aisle/people.cfg --out "$u/routes-ok.json"
python -B -X utf8 tools/walk.py examples/aisle/trap.cfg examples/aisle/people.cfg --out "$u/routes-review.json"
```

**walk.py** 输入路径表、客室表，次序固定。`$u` 是前面建好的实验目录。无 BOM 的旧文件可加 `--encoding gb18030` 等实际编码。可选 `--out` 要求已存在的父目录和新文件。退出 0 为未发现声明连通问题，1 为需检查，2 为格式、范围或运行错误。第二条预期 1。用 `places` 查文件序、行号、坐标、候选路径点和可通行的出入口序号。`review` 解释可疑情况。`no_level` 计入 `no_entry` 与 `no_exit`，三项不可相加。

仅处理独立单节车的简单 `pathpnt`、`pathlink`、`pathlink_oneway`、`entry`、`exit`、`drivpos`、`passpos` 等逐行结构。允许常用脚步与照明字段跳过，售票点、验票点只校点号。禁用段、包含、连挂和额外语法需另行确认，本工具遇到未支持的块会退出。高度及距离按双精度做候选近似，极近、同距和高差边界需与目标程序对照。不会判断实际身体净空、售票可用、折椅状态、真实选路和站点客流。图示及本机 7 份读数见 [客位章节](../manual/07-displays.md)。〔L49〕〔L50〕〔L51〕

## 引擎、窗口和记录

### 窗口静音为什么还有后台下载

本机 0.3.62 的环境音管理器另查录音包。它在启用且没找到清单时会发起约 283 MB 的资源下载。静音和禁查更新不能阻止它。每换一个空用户目录还可能重来。先查 `stderr.log` 的 `ambience: downloading`，再看 `profile/user/ambience.zip.part`。这里的 I/O 可能污染首载和帧时间对照，旧的教学窗口只用于观察功能。〔E51〕〔E52〕〔E53〕〔L53〕

1. 若试验内容已有授权的 `Sounds/pack.json`，照常使用它。检查 `takes` 是数组且所指录音可用。R06 试验场自带的就是空数组。
2. 若没有，`lab.py` 只在新建试验目录写带空 `takes` 的清单，经子进程的 `OMSI_AMBIENCE_DIR` 指过去，并让窗口 `ambient=0`。离屏录音自己启用声景，因此也要提供这份清单。不要把试验设置或空包装进车辆。〔E44〕〔L52〕
3. 看 `inputs.json → ambience` 的 `kind`、路径与摘要。`provided` 是随场地提供，`empty-local` 是现场建立。若 `result.json` 的 `unexpected_fetch` 为真，该轮失败。检查引擎版本及首条警告，换干净目录重跑。这只检查该资源的日志与文件特征，无法保证进程完全离线。

**边界**　该版用“启用且找到包”判定声景是否活动，可能改变地图雨声。空包适合研究独立车声。检查正常环境声、雨天混音或首载耗时，应在目标安装的合法副本中用实际声音内容单独对照，记录是否启用和缓存条件。〔E52〕

### 选取运行方式

```powershell
$lab = 'examples/Lab'
python -B -X utf8 tools/lab.py check   --exe $engine --lab $lab --out "$u/check"
python -B -X utf8 tools/lab.py preview --exe $engine --lab $lab --out "$u/preview"
python -B -X utf8 tools/lab.py capture --exe $engine --lab $lab --seconds 1 --triggers 'bench_on@0.05,bench_request@0.15' --out "$u/shot"
python -B -X utf8 tools/lab.py bench   --exe $engine --lab $lab --out "$u/b1"
python -B -X utf8 tools/lab.py session --exe $engine --lab $lab --delay 12 --seconds 22 --cues examples/cues.json --perf --warm-from "$u/b1" --out "$u/w1"
python -B -X utf8 tools/confirm.py "$u/b1" --window "$u/w1"
```

只需某一项时不用全跑。`bench` 是基础教具的一组固定场景，**其他车辆用独立子命令**，改 `--bus Vehicles/目录/本车.bus` 和 `--map maps/场地/global.cfg`，窗口另给自己的 `--cues`。车和地图路径相对内容根。输入必须是 `.workshop-lab` 标记的独立副本，不允许把标记放进玩家目录。每次复制整套试验内容，空间不足先缩为所需合法依赖。

| 模式 | 最小可查产物和边界 |
|---|---|
| check | `check/report.json` 来自 `--check 车辆 --root 内容 --deep`。检查 `ok/errors`，阅读所有警告。没有启动驾驶 |
| preview | `preview/readback.glb` 用于查引擎实际组装的预览。不会表达所有状态、材质和驾驶室显示 |
| capture | `capture/frame.png` 来自独立离屏场。`--size 960x540`、`--seconds` 和 `--triggers 名@秒,名@秒` 只控制该方法。画面存在不保证触发有效 |
| bench | 前两项和四个离屏起场，固定教具变量。`confirm` 检查摘要、GLB 结构、一条滑板色带和灯像素，附 `--window` 才要求同一教具窗口的六条记录 |
| session | `session/variables.csv`、命名截图。`--perf` 另需 `frames.csv` 与 `profile.json`。`--audio` 请求 `mix.txt`，该选项是混音跟踪，不是 WAV 录音。见下文 |

**输入。** `cues.json` 每行一对 `[相对秒, "命令"]`，非递减，加 `--delay` 后必须早于 `--seconds`，两者按程序启动后的墙钟理解。`--timeout` 是独立的进程上限，默认 240 秒，长测先加大。`trigger 名称` 直接触发。`key / keydown / keyup` 后接引擎识别的键名。`move x,y` 先移动，`click` 或 `click down / click up` 点击。`press / drag dx,dy / release` 可组拖动，需在本车另验。`--pixel-scale 1.25` 把物理图坐标除以显示缩放并取整，默认 1。`log 变量` 记录数值或串。`log pose`、`log clock`、`log mouse` 在原日志中另外查。`shot 名称.png` 用简单且互异的文件名。〔E43〕〔L30〕

**环境。** 固定低交通、无人、无时刻车、默认场景半径 0、无插件，内容、设置、临时文件和缓存使用独立目录。默认关闭可听输出。Windows 窗口通过 `private_run` 的独立桌面运行，按本次创建的进程句柄超时清理。不会切换当前桌面或发送系统全局按键。它仍调用本机程序、图形驱动和系统组件，不能保证系统不写常规缓存。`--keys arrows` 可按本机支持更换。`--view`、`--time`、`--date`、`--weather`、`--radius`、`--seed`、`--paint`、`--hof` 用于固定对照。默认 DX12，本机未据此验其他后端。`--warm-from` 只接受相同程序指纹并找到相应后端缓存的旧结果根，不跨机器分发。第一次正常启动由程序准备所需管线，玩家无须使用这套开发工具。〔U01〕〔U02〕〔N08〕

**怎样查失败。** 从 `inputs.json` 查程序与输入，再查每次的 `recipe.json`、`result.json`、`engine.log`、`stderr.log`、`warnings.txt`。重载时可能在输入发生后才画出第一帧，把延迟和总时长成对增加，先验首帧与完整终态。旧版找不到 `mouse_events` 时可读 `player::mouse`。日志正则依赖版本。进程返回 0 仍要核读数、顺序、漏图、警告和像素。发布记录前移除本机路径、账号和无关设置。**这个启动器不能验收真实客流、时刻交通、完整声场或实体外设。** 相应场景需要独立实机条件，不能从无人试验图推断。

## 离线录音和混音器时序

本机深度检查和窗口测试可静音。需要声音证据时用 `record` 单独起场。它调用目标程序的 `OMSI_RECORD` 捕获混音，不采集麦克风或桌面声音。普通窗口的 `--audio` 只跟踪请求，不能拿它的行号当模拟时间。〔E44〕〔E45〕〔E46〕

```powershell
python -B -X utf8 tools/mix.py evidence/live/audio/doors.txt "$u/normal.csv"
python -B -X utf8 tools/mix.py evidence/live/audio/short.txt "$u/short.csv"
```

两份随包轨迹隐藏了素材所在路径，保留文件名、位置、增益和时间。第一份应报 719,200 帧和 24 个声部开始，第二份 335,200 帧和 15 个开始。先创建 `$u`。`mix` 只接收单一 `E capture` 的 v1 跟踪。按 `M` 累计采样帧。`+` 是开始请求，`~` 是参数更新，`-` 是游戏要求停止，`x` 是混音器释放。输出采用首个增益和音高，`updates` 只统计次数，名称不含父目录，重名件要回原始日志区分。末尾仍活动的循环会留空，不要强补终点。〔L37〕〔L38〕〔L39〕

有授权并准备好自己的试验树后，按下面的真实工况替换路径、车号、天气、出生点和触发。`$r6lab` 指向含车辆、地图、天气、外部依赖和隔离标记的目录，**工具包没有附车**。若没有指定场地，不要套用此出生位置。`--idle` 发送全零驾驶输入曲线，不保证坡上车身静止。`--autostart` 有意省去上电，用它不能验收启动。`--picture-rate` 为每秒保存的预览帧数，默认 0.35，和音频采样率无关。

```powershell
$seq = 'bus_doorfront0@0.5,bus_doorfront0@3.7,bus_doorfront1@7,bus_doorfront1@10.85'
python -B -X utf8 tools/lab.py record --exe $engine --lab $r6lab --bus Vehicles/K9B_R06/CK6120LGEV1_T4775.bus --map maps/K9_T4775/global.cfg --view driver --time 13:05 --date 2014-03-16 --weather Weather/Shenzhen_2014.owt --seconds 15 --spawn=150,23,0 --autostart --idle --triggers $seq --out "$u/sound"
python -B -X utf8 tools/soundcheck.py "$u/sound/record/take.wav"
python -B -X utf8 tools/soundcheck.py "$u/sound/record/take.wav" --reference $old --windows examples/door-windows.json
python -B -X utf8 tools/soundcheck.py $isolated --pulses --height 0.15 --gap 0.31
```

- `record` 支持 0.2–120 秒、0 至 60 之间的正画面率。输出 `record/take.wav`、`take.png`、`take_frames`、`mix.txt`、`voices.csv` 和记录。校验 PCM16、48 kHz、双声道、数据长度、时长误差不超过 0.1 秒、混音采样帧数一致。`nonzero` 只是至少一字节非零，仍要检查静音、触发和机位。若提取器遇到不支持的日志版本，先保留原 WAV 和 trace。
- `soundcheck` 接受 ≤120 秒的 48 kHz 单或双声道。`$old` 是同速、同长、同声道、已对时的旧录音。`events` 用秒指定左闭右开区间，`pairs` 给两段等长事件名，差为后项减前项。输出整段 RMS、样本峰、接近满幅的样点数、四倍过采样峰值估计和各窗相对能量。K 权重没有做门限积分，不能报告成标准 LUFS 或物理声压。
- `$isolated` 为单独的提示音样本。按 10 ms 块取最大值找候选峰。门限为线性幅度，间距为秒。车内总线和素材分开分析。完整例子见 [八声与同向抢占](../manual/09-sound.md)。〔L14〕〔L34〕〔L35〕〔L36〕

## 用已经采得的数据复算

```powershell
python -B -X utf8 tools/observe.py evidence/live/n0490.csv examples/k9b-r06-rules.csv --out "$u/car.json"
python -B -X utf8 tools/road.py extract evidence/live/straight "$u/drive.csv"
python -B -X utf8 tools/road.py report "$u/drive.csv" --start 1.7 --end 11.7
python -B -X utf8 tools/trace.py evidence/perf01-timestamps.csv 22.5 32.5
```

- **observe.py**　按名称和序号严格一一配对，数值闭区间，文本精确匹配。缺行、多行、乱序、非有限值或不符合时非零。`--out` 写新 JSON。脚本日志的字符串若含转义或跨行要回查原文。预先指定容许范围。K9B 的 164 行是回放基线。〔L07〕〔L09〕
- **check_panel.py**　`运行根 [--out 新文件]` 或 `result.json` 所在目录。读练习四的 53 条记录、八张 PNG 和灯色，输出每帧字形，错一项即非零。故意做错的样本要失败才说明判据有用。〔L23〕〔L24〕
- **road.py**　`extract` 需要运行根的 `cues.json` 和 `session` 内结果、两份日志与变量 CSV。同一时点的 `log` 合并一行，至少两点，要求每组相同数字变量，漏采或位置失地必须复核。`report` 也可接自备有序表，`--time` 指秒列，`--ground` 和 `--wheel` 指 km/h 列。缺一个可传 `-`，至少一个可用。起止含两端。`cue_s` 为预定墙钟偏移。速度差、姿态轨迹和表中额外列的含义由车型决定。离散路径的弦长和不是精确制动距离。〔L11〕〔L12〕
- **trace.py**　读 `what=frame` 的 `t` 秒，时间严格递增，至少 3 个点，左闭右开，以间隔数除以首末时间差。P99 线性插值，慢 1% 用最慢 `ceil(n/100)` 个间隔的均值取倒数。少于 500 个间隔省略两项。`--profile 引擎报告.json` 另列引擎的整体测量窗，绝不当成同一时段的 CPU/GPU。历史样例 4,390 个间隔，约 439.132 FPS，P99 4.0 ms。`review` 为提醒，不自动判退。〔L02〕〔P10〕

## 差异、部署与签收

以下要求已经完成自有车辆装配，`$prior` 是上次内容树，`$tree` 是本次装配的 `tree`。首次没有旧版跳过第一条。`variants.csv` 要先和所有实际入口一致。每一步单独运行，直到本步确认再往下走。

```powershell
python -B -X utf8 tools/workshop.py diff $prior $tree "$project/runs/change01"
python -B -X utf8 tools/workshop.py stage $tree "$project/runs/install01" --base "$project/lab"
python -B -X utf8 tools/handoff.py plan $project "$project/change/rc01" --content $tree
python -B -X utf8 tools/handoff.py check $project "$project/change/rc01" --content $tree --out "$project/change/check01.json"
```

`diff` 逐路径算 SHA-256，`changes.json` 列增删改和两边清单，`changes.diff` 给可读文本。旧编码用 `--encoding`，另查 `text_skipped` 和只有换行或 BOM 的差异。`stage` 把内容根叠在已标记的私有底图副本上，冲突即停。`--base` 可省略，只生成有标记的装载树。实际地图、声音、通用字库等依赖需另行获准和装入底图。**不写玩家安装。**

`plan` 写矩阵、依赖和指纹。`--reuse 旧表/dependencies.csv` 只移植相同路径与摘要的依赖记录。`check` 发现待核项退出 2。`--public` 对拟公开场景另做结构筛查。`--out` 是未占用文件。按 [记录模板](../templates/README.md) 和 [签收手册](../agent/05-release.md) 填写与复查，必要时发范围更小的独立试用包，明确未过项。不得把脚本成功等同于发布批准。

```powershell
python -B -X utf8 tools/workshop.py pack $tree "$project/release/rc01"
python -B -X utf8 tools/workshop.py verify "$project/release/rc01" --content $tree
```

`pack` 以稳定排序、固定条目时间写出 `content.zip`、`manifest.json` 和 `content.zip.sha256`，随后逐项核对。`verify` 可独立重读。归档根支持 `Vehicles`、`Fonts` 和 `Languages`（仅该层的 .olf 文件），至少一辆车，拒绝链接、常见临时物和可执行文件。部分特殊插件或合法配套文件超出本工具范围，另立清单和确认流程。脚本没有判断“多余但合法命名的文件”是否需要发布。最后在空工作区解开已核包，重算路径与摘要，再接另一张目标地图。补丁另做旧基线复原与全量一致性核验。

## 哪些历史脚本值得拿来，哪些要换掉

证据号可用 `find.py` 单独查询。右列是换车时最早会出错的地方。原脚本里部分操作会写入 K9B 的目录，**新项目不要直接执行**。

| 原工程能力 | 随书保留的做法 | 换车时重建 |
|---|---|---|
| Blender 兼容试件、引擎探针〔A08〕〔A09〕 | `--fixture`、冷起场、再读 GLB、单面反例 | 插件适配、复杂材质、真实目录和外部依赖 |
| R04 批量导出和后期普通网格读写〔A28〕〔M15〕 | 拆角点、按对象、带底图和指纹的读回 | 隐面判据、照明分组、双面需求与零件表 |
| 按车型生成和总装〔A29〕〔A40〕〔A50〕 | 变量契约、版本矩阵与受控覆盖 | 电驱控制、批次、喷绘排版、车号、配置代码和资源 |
| 轴位与结构确认〔M16〕〔M17〕〔U12〕 | 独立见证点和多视差取证方法 | 驾驶眼点、扫掠体、遮挡清单和容差，单轴计算不是三角网格干涉检测 |
| 隔离运行、采集、乘客测试〔N08〕〔U01〕〔U02〕〔U03〕〔U04〕〔U06〕 | 私有桌面、时间脚本、变量与像素的双重判据 | 玩家按键、天气、停靠区、HOF、乘客包。带客场景未直接搬进工具 |
| 性能对照〔P10〕〔P11〕 | `trace` 同窗和反序对照、`audit` 区分引用与唯一文件 | 特定显卡传感器、逐项消融、启用状态和几何分组 |
| 声音制作和试验〔S03〕〔S04〕〔U05〕〔S05〕〔S06〕 | `record`、`mix`、`soundcheck` | 录音许可、旧素材、切点、曲线、事件与扬声器评价 |
| 私有投放、增量检查、重建〔U07〕〔U08〕〔U09〕〔U10〕〔U11〕〔U13〕 | `mount`、`stage`、`handoff`、`pack` 和 `verify` | 批准覆盖集、补丁应用器、操作说明和每辆车的完成判据 |

## 三种电显、IBIS、报站和双雨刮

```powershell
python -B -X utf8 tools/test_transit.py
python -B -X utf8 tools/service_check.py ./Install --vehicle Demo --prefix tx_ --prefix txv_ --trigger cp_microphone --trigger cp_microphone_off --trigger IBIS_vor --trigger IBIS_sync
python -B -X utf8 examples/signs.py k++ ./hd.png
python -B -X utf8 examples/signs.py rd24 ./scroll.png --tick 5 --side
```

- [专项测试](test_transit.py) 只用标准库，已并入 `tools/selftest.py`。可追加 `Signs`、`Service` 或 `Wipers` 单独运行。只检查教学输入、合成对照和参考代码。
- [入口检查](service_check.py) 只读 `Install/Vehicles/Demo` 下的全部 `.bus`。替换根目录、车辆目录名、私有前缀和必需触发器。每个 `--prefix` 匹配脚本读取及写入，区分数值和字符串。自有前缀无引用也报告错误。每个入口输出一行 JSON，行号从 1 起，0 表示整个入口。退出 0 表示指定范围无异常，1 表示存在错误，2 表示需复核或参数与输入问题。
- 输入默认 `utf-8-sig`，按需传 `--encoding`。使用与 [audit.py](audit.py) 相同的入口引用及脚本扫描，包含入口直接引用的缺文件和脚本结构问题。没有执行宏，不深入扫描模型，不猜测动态变量、复杂包含、混合编码和玩家键位。品牌差分先合到独立完整副本再检查。实际声音还要做[按键、班次、录音和混音核查](../manual/22-announcements.md)。
- [图片检查](../examples/signs.py) 命令行需要 Pillow。按两车使用的协议读一张本地图片。K++ 输出控制缝范围和待遮行。RD24 第 0 步为完整首帧，`--side` 只看右 112 列。参数 `--tick` 计滚动步数。命令不解析 HOF 或模拟材质、背光和帧率。详见[排版和点阵规则](../manual/20-signs.md)。
- [IBIS 和按键](../examples/service.py) 与[雨刮几何](../examples/wipers.py) 是可导入的参考函数。前者是早期实验，接收已归一化的物理站，后者接收三维线段、通过相位或固定玻璃网格。两者均不读取游戏安装。

## 单独跑接管与退条测试

在仓库根用 `python -B -X utf8 tools/test_handover.py Rows` 检查班次、按键、退条与末条。改用 `Cab` 检查中屏、气压针、刮片投影和号牌。两组已接入总测试。输入与边界见[实现](../examples/handover.py)，实际车包检查见[交付流程](../manual/26-cab-release.md)。
