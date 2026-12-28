# 签收一份玩家真正会装的包

交付前先写完一句话。“在引擎构建 ___、地图 ___、输入 ___ 下，用这份指纹为 ___ 的包，按说明能完成 ___。已知还没覆盖 ___。” 如果这句话中间需要开发目录、作者的默认按键、旧字体缓存、调试预置或未声明的人物，先补依赖或缩小声称的交付范围。

## 定义范围和阻塞项

- **P0** 代表这个目标下不能失去的能力，例如文件来源与权限、正常装载、控制、停住、正确视野、基础客流和可恢复性。失败不能写“完整通过”。需要先给试用版，就在文件名与首屏写明用途和限制。
- **P1** 是约定的玩法、舒适度、画质、性能和兼容性。按目标提升优先级，例如雨夜线路的雨刷可升 P0。对外设缺失、第二平台、长线耐久等未测项，列环境和下一步，不填默认通过。
- **不适用** 需要与车型或约定直接相关的依据，缺设备叫受阻。可选功能若随包提供，就要验其开、关、恢复和依赖。模板是起点，增加联挂、特殊票制、无障碍等专用项，不要删掉做不到的测试来提高比率。

## 一份候选如何登记

先在 `variants.csv` 列出全部 `Vehicles/系列/入口.bus`。多个预设可共享同一入口，但 `key` 必须唯一。检查 `acceptance.csv` 里的判据和默认优先级。以下接续生产篇的 `$project` 和 `$tree`，没有单独装配时令 `$tree = "$project/content"`。

```powershell
$rc = "$project/change/rc01"
python -B -X utf8 tools/handoff.py plan $project $rc --content $tree
Get-Content -LiteralPath "$rc/stamp.json" -Raw -Encoding utf8
python -B -X utf8 tools/handoff.py check $project $rc --content $tree --out "$rc/preflight.json"
```

若上一章已经生成该目录，就从读取开始。初次 `check` 预期退出 2。把控制台前 12 条与完整 JSON 区分。每次 `--out` 使用新文件。

1. `stamp.json` 的 `content_id` 是**路径、字节数和文件摘要清单**的确定性指纹，`scope_id` 标识车型和用例母表。它们与 ZIP 二进制摘要不同。把对应值写入 `runs.csv` 的 `build_hash`，另填真正运行的 `engine_hash`、场景、时窗、命令、结论和未覆盖项。
2. `matrix.csv` 每款每项一行。保留原判据，填写状态、运行编号、实测结论和工程根内证据文件路径。一次运行可以支持多个判据。证据多件时先写一份索引文件。继承旧版证据必须在“限制或豁免依据”写新旧指纹、未变依赖和有效范围。一次失败另记问题单，改进后用新候选验证。
3. `dependencies.csv` 为每个实际输出文件列出路径和摘要。把 `sources.csv` 的编号按 `|` 分隔填写来源，用途、范围与依据各自说明。处置列填“仅本地”或“可分发”，未核留空。公开目标用 `check --public`，工具只识别部分明确冲突，按手册 13 逐个审阅。它不能理解合同或判断署名是否充分。
4. 换一份候选重新 `plan` 到另一个新目录。可附 `--reuse "$rc/dependencies.csv"` 仅复用同路径同字节的来源记录，授权时效和用途仍要复核。测试表重新开始，不能用另一个车号的截图掩盖该入口实际没装进游戏。

工具识别缺项、重复、改写判据、缺失证据、指纹变化及部分状态错误。所有行都写“通过”且指向同一份无关文本也可能在形式上过关。**逐项抽看原始证据、判断因果和批准范围始终由实际验收人负责。**

## 从实际 ZIP 反向安装一次

```powershell
$drop = "$project/release/rc01"
python -B -X utf8 tools/workshop.py pack $tree $drop
python -B -X utf8 tools/workshop.py verify $drop --content $tree
$reopen = "$project/runs/reopen01"
if (Test-Path -LiteralPath $reopen) { throw 'Choose a fresh target' }
Expand-Archive -LiteralPath "$drop/content.zip" -DestinationPath $reopen
python -B -X utf8 tools/workshop.py verify $drop --content $reopen
python -B -X utf8 tools/audit.py $reopen --prefix study_ --decode --out "$project/runs/A_final"
python -B -X utf8 tools/workshop.py stage $reopen "$project/runs/S_final" --base "$project/lab"
```

逐条执行并检查退出码。这里解压的仅是自己刚建立并校验的包。允许 `Vehicles`、`Fonts` 及 `Languages` 下的 .olf 语言索引。试验地图另放，玩家用复制安装时把说明放在 Install 外，开发日志和原始母版另存。游戏根目录有配置、启动器和复杂依赖，试验场只接入必要的已知内容副本。`stage` 发生同名异物会停止，用差异表定位，不要强行覆盖。

用 `S_final`、同一个程序和未修改的入口先做 `check`、固定机位和短场实测。最后以玩家常规选车、启动车辆、运营一程、卸载还原的路径签收。`lab.py` 禁插件、零交通、无人乘车的默认试验不能单独证明联网、真实乘客、额外插件或真实键盘冲突。一条实机链至少关联包、命令、地图/车场/时刻、输入、视角、结果和警告。实际只跑了其中两款，明确列出另外几款的覆盖层级。

### 同号修订与增量

K9B 的正式车包 3,697 个文件。补修增量内有 164 个目标文件，原记录把它们分成 121 个修改和 43 个新增。此番重新逐文件核了车包和 `Package`，核了外层完整档案、内部 ZIP 及增量的每个目标文件。未将旧基线重新合成。〔C10〕〔C11〕〔C38〕〔L22〕

通用方法是保留旧、新两份完整清单。只在**精确旧基线**上试装。检测缺失和同名自改项，模拟覆盖到全新副本。新增、修改、移除分别计数。需要移除旧文件时，简单覆盖压缩包无法保证清理，优先提供独立新目录的整包与迁移清单。将结果对比到新完整树，再执行相同的开机与恢复试验。`workshop.py pack` 只制作完整包。

## 给三种读者留三条入口

1. 玩家先读“怎么选对版本、装到哪里、如何备份、怎样第一次开走、在哪换目的地和恢复按键”。列已测地图、插件、选装及限制。自定义 HOF、涂装、键鼠配置按清单迁移，遇到同名项先保留用户原件。
2. 验收者先看整车、差异图、实测范围、失败和边界。按编号跳到每次原始结论。明确本版没有动什么。报告图片要标输入版本与相机，不让旧图伪装成新测。
3. 下一位作者从 `resume.md`、`release.md`、生成器入口、`parts.csv` 和验收编号复工。保存制作源码、程序与依赖版本、配置、目标树、命令、测试用例、结果和待处理项。开发者能从新建工作区重建和撤回，才算真的移交。
