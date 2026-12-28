# 带客采集、驾驶视野与性能归因

`lab.py` 原有隔离方案适用于单车对照，默认仍为零交通和零乘客。本轮将创维的采集选项收敛成 `capture --scenario`。接口尚未试运行，目标程序须支持相应开关和诊断变量。此处给出下一轮操作说明。

## 用车场复现空牌问题

先在获准的独立试验目录准备有乘客、有效站位及路线的地图、车辆和 HOF。校准台没有运营内容。选取有效的出生点，确保打开的入口位于候车范围。复制[场景表](../examples/scenario.json)改变控制量。

```powershell
python -B -X utf8 tools/lab.py capture --exe $engine --lab $lab --bus $bus --map $map --hof $depot --spawn=$spawn --seconds 25 --triggers $events --scenario examples/scenario.json --out ../RunA
```

`$bus`、`$map` 相对 lab 根。`$events` 由车辆提供，用 `名称@秒` 逗号连接。示例只保持脚刹，须自行给上电和开门事件。输出留在新目录。完整地图会复制，请先估算空间。保留原启动器的隔离标记、无插件和独立用户配置。

| 字段 | 用法 |
|---|---|
| passengers、riders | 启用乘客系统和初始车内人数分开。乘客轨迹写到 capture/pax.trace。`settings` 仅接收指定的四种整数设置 |
| traffic、timetable | 环境交通与其他班次车分别控制。单独打开玩家任务不需要其他 AI 班车 |
| duty | 线路、车次、发车时间三个字符串组成数组。需要相符的 HOF、地图、游戏时间和出车点 |
| camera | `capture.look` 返回 x、y、z、偏航、俯仰、视场角。调用方只加一次 sag。`clearance.project` 使用 x、y、z、垂直视场角、偏航、俯仰，先交换后三项顺序 |
| fields、interval | 选择数值变量及采样间隔。`variables` 解析目标日志。缺记录时保留原文，检查引擎版本和打印级别 |
| snapshots、suspension | 中间时刻截图与轮端记录。目标引擎不支持时不能依赖返回码判断有数据 |
| drive | 严格递增的秒、油门、刹车、方向四元组。`drive_str` 略去相同连续输入，沿用原工程提前 4 ms 的采样约定，按新版本复核 |

[采集与读取实现](../production/capture.py)保留每位乘客完整的状态变化。`moves` 只取首次进入状态的时间。`passengers` 分列初始在座、靠近、走入车厢、进入后坐下。两次同状态之间若曾经离开，不能在去重时合并。G223 的 blank 和 reset 最后都没人上车，只有 reset 曾吸引六人。下一轮用同一站点先跑无任务、明确设牌、设牌后清除和实际班次，重查首帧与每次变化。

## 方向盘会挡住多少

K9B R06 的[视野与间隙](../production/clearance.py)有两个尺度。`coverage` 对凸轮廓作屏幕边界裁剪，返回投影面积中留在画内的比例。`segment_index` 和 `silhouette` 用边跨越一列像素的位置求顶边，适合对比方向盘上沿和仪表下沿。视野内仍可能被玻璃、护罩遮挡。未命中的列返回无穷，先剔除再做汇总。

`wheelsurface` 将实际方向盘三角面投到轴向、径向，每 3 mm 一档建立旋转包络。`margin` 递归四分近接障碍，返回保守下界，受 want 截顶。下界为零只代表需继续检查。该包络覆盖整圈旋转，调柱位置仍需另采样。适合发现静态画面看起来很安全、转向时才接近的设备。

## 同机位、同窗口、同负载

[画面差分](../production/frames.py)按 `旧根/工况名/capture/frame.png` 对齐新根，读取两侧 result，统计平均绝对误差和任一通道差值超过 16 的比例。相机、雾、随机种子和自动曝光要先锁定。缺显存摘要时指标留空。不能靠全图均值发现一块空白仪表。

R05-A 通过前后完整车夹住一次拆件实验，减少热状态变化对结论的影响。先用 [trace](../tools/trace.py) 截稳定窗口，再交给[成组比较](../production/performance.py)。

```python
from production.performance import paired
def run(name,variant,start,ms):
    return dict(name=name,variant=variant,start=start,ms=ms,
                group="experiment",vehicle="Study",view="cab",
                duration=30,seconds=10,block=1)
rows=[run("A","full","2026-01-03T10:00:00Z",12.4),
      run("B","glass","2026-01-03T10:01:00Z",10.5),
      run("C","full","2026-01-03T10:02:00Z",12.8)]
contrasts=list(paired(rows))
```

上面是虚构输入。测量窗必须位于每次运行末尾，时间单位为秒，ms 是整窗平均每帧耗时。先按时间对毫秒插值，再换算 FPS。正 saved_ms 表示干预节省时间。单区组无置信区间。分区组重复要轮换干预次序，保留 flags 与对照漂移。去掉所有玻璃的结果只表示成本上界线索，不能当作实际优化收益。
