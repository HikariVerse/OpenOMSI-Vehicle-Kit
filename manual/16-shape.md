# 从握孔到曲面板件

本章起的接口均为本轮拆出或重组，**尚未执行验证**。出处与改造边界见[提取表](../start/changes.md)。下列命令在工坊根目录运行，输出路径必须尚不存在。不要向自己的主场景注入示例。

## 跟一个按钮走到游戏目录

先读[三件式按钮样件](../examples/component.py)。它把扶手、外壳和按键分成三个刚体，只有按键有行程。面板以 X 向右、Y 向前、Z 向上建立，朝前的平面由 −X 与 Z 张成。别把面对车辆的人眼里的左右直接当车辆左右。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/component.py -- ../Post01
```

| 生成位置 | 新车型如何接 |
|---|---|
| `post.blend` | 保留 `EXPORT` 集合及贴图目录，物体原点在自身枢轴，顶点保留局部坐标 |
| `export/Model`、`export/Texture`、`export/batch.json` | [mount](../tools/mount.py) 的第二个参数，另备有车辆入口的独立母树 |
| `records.json`、`key.cfg` | 前者留在作者侧。后者接入自己模型配置，仅一次。不要再拼无动画的 `meshes.txt` |
| `kit_request`、`kit_pressed` | 由自己脚本接收点击并驱动回弹。先打通按键和热点，再接真实停车请求 |

Blender 启动命令使用可丢弃的空场景。此脚本在后台重置当前场景，禁止从有未保存工作的会话调用。修改后的母版重导时要同时更新记录和导出物。`blend_export.py` 单独运行只列底图依赖，示例在生成时另写了四张底图。

## 断面放样与共同法线

K9B 的车头由不同附件分割，同一条弧线上相邻物体各自平滑会露出暗带。R04 对母曲面横向和竖向分别差分，求叉积法线。创维的网格层保存每面角 UV，避免用一个顶点的 UV 决定两面图案。两套方法可接在一起。

```python
from production.geometry import Scene, lin
from production.surfaces import loft, shell
p = Scene().part("Fascia")
def skin(u,z):
    return shell(u,z,lambda z: .61-.025*z,lambda z: .3+.02*z,
                 lambda z: -.15,.68)
normals = loft(p,"paint",skin,lin(-1,1,40),lin(0,.5,10),reverse=True,
               skip=lambda i,j: 15<=i<25 and 3<=j<6)
```

[放样与开孔](../production/surfaces.py)按采样单元留空。需要直边时把边界塞进采样站，用同一个 `skin` 构造窗洞内返边。保留的空点不代表面，图集烘焙前另行处理孤立顶点。法线字典作为 `author.geometry(..., normals=normals)` 的输入。局部变换内不返回母曲面法线，非均匀缩放需另按逆转置处理。前面朝 +Y，随采样顺序检查 `reverse`，不要盲目反一次绕序。

## 扶手在转角处发黑

沿折线每站重新取世界上方向，接近竖直会把截面旋转约四分之一圈。[扫管](../production/geometry.py)把上站径向量投到新法平面，投影几乎为零时从旧副法向恢复。短边倒圆最多占相邻边各 47.5%，避免前后弯头相互穿越。这是二次曲线过渡，严格定半径弯管应另给圆弧点。封闭路径不重复末点，急回头处拆段。管材纵向纹理用累计弧长，周向闭合处保留两列 UV。

## 座椅握孔与翻边

K9B 站表在每行插值半宽、深度和高度，用幂函数控制两边隆起。创维让两侧握孔共享横行，先切透前后两层，后施加靠背弯曲。孔口内圈用切向平分线缩进，再按厚度连接四道环。见[座椅和其他部件](../production/parts.py)。

- 快速草拟用 `seat(p,"shell","insert")`。自定义时调用 `grip_back`，行格式为高度、半宽、内孔边距中心、外孔边距中心。两端行不参与开孔。
- `rail`、`tire`、`window`、`door_leaf`、`dial`、`lamp`、`button` 是通用构造样例。它们没有整车安装位。轮胎旋转截面包含沟槽，轮圈与胎体分开。刻度盘与指针也要分成两个刚体。
- `surfaces.inset` 先挖出图案区域，再构造四周的面。印刷区和底板无重叠。适用于投币机面板，透明贴膜则要定义实际厚度与前后顺序。参见[共面返修](../review/06-iteration.md)。
- 阵列多个扶手时使用 `repeat`。镜像要翻转顶点和面角 UV 次序。反向字样需要自己另给印刷面。同步独立显隐或交互的零件不可合批。

下一步看[材质和总装](17-binding.md)。
