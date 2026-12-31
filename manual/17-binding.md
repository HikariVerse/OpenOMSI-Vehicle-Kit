# 贴图、光照与批量总装

## 四类材质走不同路径

| 用途 | 可调用的实现 | 容易踩的坑 |
|---|---|---|
| 均匀色块 | `Tile.cell("paint",i,j,cols,rows,flat=True)` | 采中心可减少 UV 拆点。灯面、高光、织物禁止压成同一采样点 |
| 透明字面 | [Decals](../production/atlas.py) 的 `new` 和 `render` | 先按高度排版，半像素内缩，再外扩两圈 RGB 并恢复原 alpha。小字号仍需观察缩小串色 |
| 颗粒地胶 | [stock](../production/finish.py) | 底色、轧制纹、片状碎粒和鞋印共享高度场。法线与 ORM 先降一档，避免用颜色对比强度直接定义凹凸 |
| 玻璃与反射 | [shader](../production/author.py) 与 [material](../production/config.py) | Blender 节点只供预览，目标 CFG 还需显式绑定反射、透明、深度与发光变量 |

```python
from production.finish import stock
palette=[(42,60,80),(50,72,91),(33,46,66),(81,101,123),
         (120,132,141),(159,168,175),(192,198,199)]
albedo,normal,orm=stock(73,512,palette,(57,76,96))
```

如用 `floor.png`，配套图按 `floor_nn_gl.png`、`floor_orm.png` 存放。ORM 按遮蔽、粗糙度、金属度顺序。仅预览节点用 `companions=True`。把这些附图与反射图放入母树 Texture，导出批目录只放 O3D 实际引用的底图。`rain_texture` 是可控种子的水珠膜，还需自己生成刮扫区和可见条件。

## 为什么先单独投射接收面

K9B 早期遇到立柱附近投影偏移的问题。若地板定位射线直接打整车，第一击可能落在悬空线束上。[接触阴影](../production/contact.py)先用接收面自己的 BVH 得到位置，再朝固定遮挡件发射余弦分布的短射线。每次命中按距离作连续衰减。将门、选装和会翻起的座面从遮挡件里剔除，否则拆走座椅仍有黑影。

`bake(receiver, casters, corner, right, up, width, height, nx, ny)` 在 Blender 内返回按图片行序排列的二维遮蔽量。法向为 right × up。NaN 表示该像素没找到接收面，保留空区遮罩。先只选一块平面，斜台阶逐面展开。原始经验见[内饰手册](03-cabin.md)。

## 读回、分件和配置

[短索引 O3D](../production/meshio.py)继承 K9B R06 的顶点与材质重排。`O3D(path).triangles()` 返回作者坐标下的三角形。`subset(mask,new_path,compact=False)` 保持材质槽次序，若压缩则必须重建 CFG 的同名槽次号。`blender(collection,material)` 通过回调重建 Blender 对象，回调参数依次为槽序、文件名和 11 个材质参数。只接收普通刚体、短索引、SWAP 矩阵和有材质的自有网格，无法恢复修改器与原始四边面。

创维会把设计静态高度补偿应用到簧载件的对象位置和旋转枢轴，车轮排除。为同一部件调用 `geometry(part,coll,material,sag)` 和 `record(part,sag)`，或从对象收集 `from_object`。平移方向向量不加静态高度。游戏使用 [jig](../tools/jig.py) 的符号约定。

```python
from production.config import model
from production.interior import Screen,declarations
def build_panel(records,batch):
    slots={"speed":Screen("kit_text","MyDigits",96,32,(250,216,143))}
    header,styles=declarations(slots,batch)
    styles["outside.png"]=dict(alpha=2,env=("reflection.bmp",.31))
    styles["led.png"]=dict(emit=("kit_ready",1.4,"mask.png"),clean=True)
    return header+model(records,batch,styles)
```

用实际导出槽名 `tt_speed.png` 选出动态屏，字体与字符内容由新项目提供。已有文字槽时指定 `offset`。同名同图的局部覆盖键为 `(对象名,文件名,同名次号)`，不等于材质总索引。图层顺序取决于 records 顺序。`extra` 用于受信任的局部指令，`links` 回调用来写本车灯光分组。选装条件、入口和路牌没有默认推断。

## 两批共用一套构建输入

原先按批次顺序复用第一批的共用件，若改了静态下沉量或材质，第二批可能接到旧网格。[增量合并](../production/pipeline.py)提供了更显式的记录方式。

1. 导出时用 `fingerprint({"generator":src,"sheet":texture},params)` 得到输入摘要。params 包含 Blender 版本、上下游依赖、尺寸与 sag。把结果写进 `record["input"]` 并随导出存档。指纹只覆盖提供的输入。
2. 下次按当前输入重算。不同就重新导出该件，相同才选旧记录。禁止给旧输出补写今天的摘要。
3. 把 `(批目录,原记录,当前摘要)` 按绘制顺序交给 `merge(plan,out,styles)`。它读取批记录，拒绝冲突和摘要不符，输出新批目录并返回模型 CFG。每批必须带上所需底图。共用底图可同名同字节，车型私有底图要另命名。
4. 新母树写入 CFG、入口、脚本和外部依赖，再依次接 `mount → audit → stage → lab → handoff → pack`。见[工具命令](../tools/README.md)。相同摘要只能证明所列字节一致，静态检查不能证明屏幕已亮。

## 用一扇窗和一个灯位校准材质

固定背景、曝光、天气和时刻，先做一扇可从内外观察的窗、一片邻接车漆和一个灯位。每次只改一个量。保存底图 alpha 范围、法线、槽次、绘制次序、CFG 和目标引擎版本。`production.config.material` 能写出指令，是否生效还要看当前运行路径。Blender 节点、ORM 图或参数名本身不能证明实机支持。

| 观察对象 | 候选做法 | 需要淘汰的结果 |
|---|---|---|
| 通透区、深色侧窗、陶瓷黑边 | 将实体盲板、不透明黑釉、胶唇和透光孔分开。先做单一有效透光层，深色窗用底色和透射共同控制。内外需要不同效果时按面向分离，逐层开关检查 | 黑釉误透光、整片挡风像黑漆、两侧玻璃累积后客室消失、窗框被透明排序吃掉 |
| 反射、开扇与雨层 | `alpha=2` 在本工具输出 `[matl_alpha] 2` 和 `[matl_noZwrite]`，2 是模式号。核底图 alpha 和可见面。按外层玻璃、内层观察、移动窗、湿膜逐项加入，检查渲染顺序 | 正看正常，斜看门后人消失，开门中段反射留在原地，雨层把仪表或黑边盖白 |
| 油漆、金属、橡胶 | 车漆保留连续宽高光，镀饰窄而亮，拉丝与铸件弱化。胶条和胎侧分明度及粗糙度。贴花按面板弧长放样，在缝处裁给活动件 | 全车同一亮度的白边、贴花与漆面共面闪动、车门开了车号还在原处 |
| 内饰、仪表与布料 | 对比仪表硬壳、软包、消光塑料、布座和金属杆的亮部宽度。重复织纹用适合缩小的纹理。独立屏幕用局部发光蒙版和状态变量 | 逆光丢失表盘、夜里织物自亮、日间黑屏、驾驶位无法辨认挡位、暗舱亮键无层次 |
| 灯罩和受光区 | 罩面保留反射，发光限制在灯芯或导光条。日间熄灯、示宽、主灯、远光、倒车与刹车各有返回暗态。分别查罩内亮面、亮点、真实光束、地面或内饰受光 | 整片灯罩漂白、近远光只换贴图、左右重复光斑、断电留亮。参见[环境与光](10-environment.md)和 F44 |

**量值的出处。** 历史 K9B T 外玻璃 `R06_ClearGlass.png` 有环境图系数 0.149，内侧 `R06_CabinGlass.png` 有 0.029。创维 B2 门玻璃 `doorpane.png` 一处用 0.66 及粗糙度 0.126。三者的底图、环境图和用途均不同，这些数值不能作透光率。新车先保留一组无环境反射的对照，固定同一底图和环境图，再试弱反射与较强反射。如更换环境图，重新比较。分别记录车外斜看对侧窗、驾驶位看暗路、夜间开舱灯三个区域。若各档无差，先排查次号、掩膜和后端，再考虑改模型。

双层客室、监视器与多层玻璃叠加时，分开记录被覆盖的屏幕面积、透明叠层和实际更新的镜面数。用同机位逐一停用候选层，确认后台确实停更。先保住正常驾驶所需视野，再判断装饰层的收益。
