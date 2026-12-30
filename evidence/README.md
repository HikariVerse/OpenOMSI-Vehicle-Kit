# 从一句结论查回原始观测

假设有人报告“上电正常，字却不见了”。先看本文的正反两个样件，再查 F61，最后回到自己工程的单面三角形。在追查 K9B 的历史争议时，顺序相反。先确认发行指纹，再查对应的源文件、测试窗口和原来的结论。**同一车号、同一轮次不能唯一标识一辆受测车。**

[36 幅原图的读法](pictures.md) 按整车、门、吊环、雨灯、电显和涂装分组。需要看原图时再切换到保留原工程的机器。

## 创维增补

[离线复算与图解](evf.md) 内含 G223 客流、G256–258 轮载、RC1 声音和覆盖验证。J 开头的出处定位指本册随附档案、章节与工具。创维原工程中的 C、G、R、T、V 等编号另属本车。使用 `J` 号回查时先核表名和范围。

## 来源号的读法

正文〔L23〕表示 [catalog.csv](catalog.csv) 的一行。用网页点编号，或在根目录执行 `python -B -X utf8 tools/find.py L23 --full`。条目给出检索词或行段、用途、相对位置、文件字节数与 SHA-256。历史文件换行、重新打包或重新写入后，要先查差异再沿用行号。素材清单内的同名编号只在那张表内有效。

| 根名 | 如何还原相对路径 | 离开本机还剩什么 |
|---|---|---|
| Kit | 这套资料解压后的根 | 实验件、读数、截图、日志和复算脚本，可离线读 |
| Project-K9B | 原工程目录，从 `03_模型`、`09_测试` 或发行目录等往下找 | 使用说明、摘出的观察与原件指纹。原工程不随书分发 |
| OpenOMSI | 本机安装根 | 本地许可证定位，其他安装需重新确认 |

引擎分析针对本地 0.3.62 快照，源码提交 `38ae2eab06854922e77fe0df9e41cd733debf857`。上游地址按该提交和相对路径构造，供另行核对。行文以本地文件为据。运行证据另钉住可执行文件 SHA-256 `f8cc2ea46ce3333552e64b08550c5b7f913c6db0a705200126a9339f873b5a30`。不能仅凭版本号断定二进制由这份工作树编译。原版 OMSI 和另一个 openOMSI 版本都需要重新验证实际行为。

## 哪些可以在没有原工程时重算

从资料根运行。每组输出都用空目录。若系统找不到 `python`，先定位自己的 CPython 3.11 或以上版本。

```powershell
$u = Join-Path $env:TEMP ("omsi-read-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $u | Out-Null
python -B -X utf8 tools/trace.py evidence/perf01-timestamps.csv 22.5 32.5
python -B -X utf8 tools/observe.py evidence/live/n0490.csv examples/k9b-r06-rules.csv --out "$u/state.json"
python -B -X utf8 tools/road.py extract evidence/live/straight "$u/drive.csv"
python -B -X utf8 tools/road.py report "$u/drive.csv" --start 1.7 --end 11.7
python -B -X utf8 tools/mix.py evidence/live/audio/short.txt "$u/short.csv"
python -B -X utf8 tools/mix.py evidence/live/audio/doors.txt "$u/doors.csv"
```

- **帧时间**　[20 个窗口](frame-recheck.csv) 是从 R05-B 每轮原始帧时间戳按开始含、结束不含重算。有效间隔数、FPS 与 P99 按原表精度逐一核对。随书给出首轮的时间列供重算，另外 19 轮需原件。历史配置差异、背景波动与统计限制见 [性能复盘](../review/03-diagnosis.md)。〔L02〕
- **上电与门**　[164 个值](live/n0490.csv) 对应 [20 个阶段](../examples/k9b-r06-phases.csv)。已有读数用于建立回放区间，不能声称预注册或覆盖全部工况。先查列名、序号和状态转移，再看各个值。〔L07〕〔L08〕〔L09〕
- **直线驾驶**　[21 批记录](live/drive.csv) 来自窗口输入与车辆位置。`cue_s` 是计划投递时刻，帧内实际时刻会偏移。`Velocity` 与 `Velocity_Ground` 的差能提示轮速和地速不一致，不能单凭这条短直线推断弯道稳定性。保留了 [输入](live/straight/cues.json) 和 [文本输出](live/straight/session/stderr.log)。〔L11〕〔L12〕〔L13〕
- **提示音**　[常规](live/audio/doors.csv) 与 [短间隔](live/audio/short.csv) 均可由混音事件重建。`request_s` 是新声部的请求，`stop_s` 是显式停止，`release_s` 是引擎回收。三者不可混用。素材时长与峰数查 [录音窗口统计](live/door-statistics.json)。本书没有原录音，无法靠 CSV 还原音质。〔L14〕〔L34〕〔L35〕〔L36〕
- **成品身份**　[R06 指纹](r06-integrity.json) 核对 3697 个安装条目和完整包内的发行 ZIP，并检查细节增量内的 164 个目标文件。没有重建所有旧版底包。[七车静态读回](fleet-recheck.csv) 的面数按全引用或文件去重计算，均未按运行中的显隐裁切。每个入口都有一项替换图通道提醒。原图最低 alpha 为 255，这只排除了原图里真实的半透明信息丢失。〔L18〕〔L22〕

## 刻意让实验失败

[练习四](../examples/README.md) 只反转显示面的两个三角。两组 53 个值都通过，正例八张字形可读，反例八张都失败。灯色仍然正确。核对 [正例记录](live/signals/check.json) 和 [反例记录](live/reversed/check.json)，再看同名原始帧。这个对照能证实在此样件中绘制方向是因果变量。遇到自己的空屏，仍要另测纹理绑定和脚本。〔L23〕〔L24〕

鼠标例保留了 [两次记录](live/picking/record.json)，原始投点落在同一开关，用窗口缩放修正后才命中移动件。另一次窗口运行退出码 0 却缺少取样，留作 [不完整样本](live/incomplete.json)。图像为自制样件的引擎实拍。日志为定位所需的摘录，路径、设备目录和声音层的素材路径做过简化。缺少水纹理和 Steam 集成的警告保留在对应记录中，不能写成整场无警告。〔L10〕〔L19〕〔L30〕

## 有获准使用的 R06 时再复做

不需要把工程放进书里。下面的 `$r6` 指原工程的 R06 目录，`$engine` 指匹配的可执行文件。使用上面新建的 `$u`。先照 [运行说明](../tools/README.md) 检查版本与依赖。在新的临时根中合并 Trial 的底图和 Package 的车辆，禁止使用玩家根目录。冷缓存按实测加长开场等待，运行时长要覆盖全部事件。

```powershell
python -B -X utf8 tools/audit.py "$r6/Package" --prefix k9_ --decode --out "$u/scan"
python -B -X utf8 tools/workshop.py init Example "$u/holder"
Copy-Item -LiteralPath "$r6/Trial" -Destination "$u/r6base" -Recurse
Copy-Item -LiteralPath "$u/holder/lab/.workshop-lab" -Destination "$u/r6base/"
$r6lab = "$u/lab"
python -B -X utf8 tools/workshop.py stage "$r6/Package" $r6lab --base "$u/r6base"
$envArgs = @('--exe',$engine,'--lab',$r6lab,'--date','2014-03-16','--weather','Weather/Shenzhen_2014.owt')
$front = @('--bus','Vehicles/K9B_R06/CK6120LGEV_N0490.bus','--map','maps/K9Lab/global.cfg','--view','std','--time','08:25','--hof','K9B')
python -B -X utf8 tools/lab.py session @envArgs @front --seconds 46 --delay 20 --out "$u/door" --cues examples/k9b-r06-cues.json
python -B -X utf8 tools/lab.py session @envArgs @front --seconds 36 --delay 20 --out "$u/road" --cues examples/r06-straight.json
$mic = @('--bus','Vehicles/K9B_R06/CK6120LGEV1_T4775.bus','--map','maps/K9_T4775/global.cfg','--view','driver','--time','13:05','--spawn=150,23,0','--autostart','--idle')
python -B -X utf8 tools/lab.py record @envArgs @mic --seconds 15 --out "$u/reg" --triggers 'bus_doorfront0@0.5,bus_doorfront0@3.7,bus_doorfront1@7,bus_doorfront1@10.85'
python -B -X utf8 tools/lab.py record @envArgs @mic --seconds 7 --out "$u/short" --triggers 'bus_doorfront1@0.5,bus_doorfront1@1.23,bus_doorfront1@2.0'
```

[环境音隔离前后核对](ambience.json) 保留同一构建的窗口日志特征和录音数据。早期独立用户目录共留下 17 个环境包临时文件，合计 1,206,934,243 字节。文件长度只描述磁盘残留。修订后的空台和 R06 试验分别命中临时空包与原场地清单。校准台录音全静音，R06 常规门声摘要与原记录一致。未用这些窗口作性能基准。复现条件见 [工具说明](../tools/README.md) 与 F66。〔L52〕〔L53〕

本次复测使用同机同后端热缓存。常规开关门连续两次录得 719200 个采样帧，与保留的旧驾驶位混音逐字节一致。短间隔复测揭示 F63。这里没有改动车辆逻辑。窗口事件、离线捕获和人耳判断分别记录。若要判断乘客会不会觉得违和，还需让听者在代表性车速和位置做等条件试听。

## 两车 1.1 的离线复核与可复做部分

[汇总记录](service-record.json)〔Y01〕以两车 1.1 修订为范围，对应的项目运行环境为 openOMSI 0.3.64。记录区分修复前的两个候选包、当前暂存树、本机安装和原工程离线脚本回放。入口数按 K9B、创维顺序。图牌样本按文件计，四步的整屏与侧裁合计 177 × 4 × 2 份点阵对照。雨刮间隙按原工程运动位置计算。雨声来自项目已有的频谱记录。原始车包、地图、素材、执行器和日志均未收录。本轮无游戏内实测。

随书复做请运行 `python -B -X utf8 tools/test_transit.py`。它使用[教学 HOF](../examples/lesson-17.hof)和自行构造的像素、按键、站序、几何与漏登记试件，覆盖〔Y02〕〔Y03〕〔Y04〕〔Y05〕〔Y06〕〔Y07〕。仅凭 JSON 汇总无法重放原车。复核自己的输入见[专项命令](../tools/README.md)。

## 区分同名候选包

[本轮摘要](rc110.json) 按四份 ZIP 的 SHA-256 锁定直臂、逐条报站与切车重绘版本。它记录项目离线检查，未收录原车文件。[上一轮记录](service-record.json) 保留当时的站序和雨刮参数。两个阶段分开引用。L29 加入新增测试，Y03 标明旧实验用途，因此更新对应工具摘要。Y08–Y10 分别指向本轮记录、独立教学模型与合成测试。
