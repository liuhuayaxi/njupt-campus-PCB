# 南邮仙林校园文创

![校园文创全家福：贴纸、图腾柱模型、内雕水晶、四款纪念 PCB 与三款展示架、校园纪念章](previews/family.jpg)

以南京邮电大学仙林校区为主题的一套校园纪念品，设计文件都在这里，可以自己打印、制板，或交给厂家制作。上图为渲染图。

| 纪念品 | 有什么 |
| --- | --- |
| [战邮图腾柱 3D 模型](#战邮图腾柱-3d-模型) | 按公开资料复原，可编辑，也可直接 3D 打印 |
| [纪念 PCB](#纪念-pcb) | 四款：图腾柱、图书馆、南大门、三好亭，正面是仙林校区地图 |
| [3D 打印极简展示架](#3d-打印极简展示架) | 三款桌面支架，横放竖放都行，免螺丝 |
| [内雕水晶方块](#内雕水晶方块) | 10 cm 玻璃方块，里面是缩小的图腾柱 |
| [贴纸](#贴纸) | 两套 B5 贴纸，各 25 枚 |
| [校园纪念章](#校园纪念章) | 通体金色，镜面底配磨砂浮雕 |

[在 Releases 下载完整工程](../../releases/latest)

## 战邮图腾柱 3D 模型

<table>
  <tr>
    <td width="46%" align="center">
      <img src="previews/totem-render.jpg" alt="战邮广场图腾柱渲染预览" />
      <br /><sub>东北侧与东立面渲染预览</sub>
    </td>
    <td width="54%" align="center">
      <img src="previews/totem-details.jpg" alt="战邮广场图腾柱浮雕与题刻细节" />
      <br /><sub>浮雕与题刻细节</sub>
    </td>
  </tr>
</table>

| 文件 | 用途 |
| --- | --- |
| [Blender 源工程](models/zhanyou-totem.blend) | 用 Blender 5.2 打开。柱脚、柱身、转角铭板、16 块浮雕和信鸽可独立编辑；题刻已转为网格。 |
| [GLB](models/zhanyou-totem.glb) | 带材质的通用交换格式，单位为米。 |
| [USDZ](models/zhanyou-totem.usdz) | 可用 macOS 或 iOS 的快速查看旋转预览。 |
| [200 mm STL](models/zhanyou-totem-200mm.stl) | 单色打印模型。按毫米导入，总高 200 mm，约 1:50；切片时留意薄翼尖、鸟喙和悬垂处。 |

模型按公开报道的约 10 m 总高复原，从柱脚到信鸽翼尖，不包含广场圆台和校歌墙。四面纪年及图案以视觉复原为主，其中 1958、2005 两面的方位及配对尚无近照确认。

## 纪念 PCB

<table>
  <tr>
    <td width="36%" align="center">
      <img src="previews/pcb-front.png" alt="仙林校区地图正面预览" />
      <br /><sub>共用正面 · 仙林校区地图</sub>
    </td>
    <td width="64%" align="center">
      <img src="previews/pcb-backs.jpg" alt="四款 PCB 背面：战邮图腾柱、图书馆、南大门和三好亭" />
      <br /><sub>四款背面 · 战邮图腾柱、图书馆、南大门、三好亭</sub>
    </td>
  </tr>
</table>

| 款式 | 嘉立创EDA专业版工程 | Gerber 制板包 |
| --- | --- | --- |
| 战邮图腾柱 | [zhanyou-totem.epro2](pcb/zhanyou-totem.epro2) | [Gerber ZIP](pcb/gerber/zhanyou-totem-gerber.zip) |
| 仙林图书馆 | [xianlin-library.epro2](pcb/xianlin-library.epro2) | [Gerber ZIP](pcb/gerber/xianlin-library-gerber.zip) |
| 仙林南大门 | [xianlin-south-gate.epro2](pcb/xianlin-south-gate.epro2) | [Gerber ZIP](pcb/gerber/xianlin-south-gate-gerber.zip) |
| 仙林三好亭 | [xianlin-sanhao-pavilion.epro2](pcb/xianlin-sanhao-pavilion.epro2) | [Gerber ZIP](pcb/gerber/xianlin-sanhao-pavilion-gerber.zip) |

四款板框均约 61.09 × 88.98 mm。用嘉立创EDA专业版导入 `.epro2` 即可编辑。v1.1.1 将背面图案和地标名称改为两组实心填充，直接使用板框坐标。使用旧版工程的朋友请重新下载并导入新版。

**核对背面方向**：在 3D 预览中选「底面」。图腾柱竖读时挂孔在左上角，另外三款横读时挂孔在左下角，地标名称都应从左往右读。可对照[工程与 Gerber 的底视图](previews/pcb-back-check.png)。从顶面透看底层时会看到反字。

**制板**：按款式单独上传对应的 Gerber ZIP。原制板包的背面方向已经核对，内容保持不变，无需再镜像。下单前请在板厂预览中复核底面文字和挂孔位置。

这是装饰性裸板设计，正面的焊盘和封装用于表现校园地图。核对图由工程和 Gerber 文件分别渲染。新版尚未在嘉立创EDA客户端完成 3D 复核和完整 DRC，也未实物打样。PCB 原创设计，底稿署名：SuniShi。

## 3D 打印极简展示架

配套三款免螺丝、可翻面展示的桌面支架（适配 61.092 × 88.981 mm、R3、1.60 mm 厚裸板，卡槽净厚 2.10 mm），完整打印参数与装配步骤见 [stands/README.md](stands/README.md)。

![三款极简展示架对比：01 细边、02 悬浮、03 双轨](previews/stand-trio.jpg)

<table>
  <tr>
    <td width="56%" align="center">
      <img src="previews/stand-six-views.jpg" alt="三款展示架横竖六种效果" />
      <br /><sub>三款展示架横竖六种效果</sub>
    </td>
    <td width="44%" align="center">
      <img src="previews/stand-float-map.jpg" alt="悬浮款展示正面仙林校区地图" />
      <br /><sub>02 悬浮款 · 正面地图效果</sub>
    </td>
  </tr>
</table>

### 打印文件与源工程

- **三款单盘合打**：[00-trio-single-plate.3mf](stands/3mf/00-trio-single-plate.3mf)（含细边竖版、悬浮横版、双轨通用版共 6 件，[单盘布局参考](previews/stand-single-plate.png)；以 A1 mini / 0.4 mm / 0.20 mm 估算约 59 分钟、耗材约 30 g，无支撑）
- **分款 3MF**（每份含完整两件，按自有耗材与机型配置切片）：

| 款式 | 特点 | 竖放（地图、战邮图腾柱） | 横放（图书馆、三好亭、南大门） | 后仰角 |
| --- | --- | --- | --- | --- |
| 01 细边 | 三面窄框，提起细框换面 | [01-line-portrait.3mf](stands/3mf/01-line-portrait.3mf) | [01-line-landscape.3mf](stands/3mf/01-line-landscape.3mf) | 8° |
| 02 悬浮 | 半框圆座，底部悬空约 27 mm | [02-float-portrait.3mf](stands/3mf/02-float-portrait.3mf) | [02-float-landscape.3mf](stands/3mf/02-float-landscape.3mf) | 6° |
| 03 双轨 | 两只独立支脚，调节间距通用 | [03-pair-universal.3mf](stands/3mf/03-pair-universal.3mf) | 同左，调整两脚间距即可 | 13° |

- **单件 STL**：[`stands/stl/`](stands/stl/)（按 `01-line`、`02-float`、`03-pair` 分类，单位 mm）
- **交互预览 USDZ**：[`stands/usdz/`](stands/usdz/)（含三款合影 [`00-trio.usdz`](stands/usdz/00-trio.usdz) 及 6 个独立装配模型，macOS 访达按空格即可旋转预览）
- **源工程与参数脚本**：[minimal-stands.blend](stands/minimal-stands.blend)（Blender 5.2）、[stand.py](stands/stand.py)（依赖 `numpy` 与 `manifold3d 4.x`，可调整板厚与 `PCB_SLOT` 重建 STL）

> 提示：所有 3MF 均已通过 Bambu Studio 2.9 无支撑试切片与闭合/装配检查，但尚未实机打样；首次打印建议先打一只双轨支脚测试板厚松紧。

## 内雕水晶方块

![战邮图腾柱内雕水晶渲染](previews/crystal.jpg)

图腾柱缩到 80 mm 高，内雕在 100 mm 见方的玻璃里。提供 [缩小版 STL](crystal/totem-in-cube.stl)、[DXF 点云](crystal/totem-points.dxf) 和 [通用 G-code](crystal/totem-engrave.gcode)，坐标系和上机前要核对的参数见 [crystal/README.md](crystal/README.md)。尚未上机打样。

## 贴纸

两套 ISO B5（176 × 250 mm）贴纸，各 25 枚，图案有校名、校门、图书馆、三好亭、战邮图腾柱等。

<table>
  <tr>
    <td width="50%" align="center">
      <img src="previews/stickers-campus.png" alt="校园版贴纸预览" />
      <br /><sub>校园版</sub>
    </td>
    <td width="50%" align="center">
      <img src="previews/stickers-college.png" alt="电光柔院版贴纸预览" />
      <br /><sub>电光柔院版</sub>
    </td>
  </tr>
</table>

| 款式 | 净版（交付印刷） | 手剪版（带裁切线） |
| --- | --- | --- |
| 校园版 | [campus-b5-print.pdf](stickers/campus-b5-print.pdf) | [campus-b5-handcut.pdf](stickers/campus-b5-handcut.pdf) |
| 电光柔院版 | [college-b5-print.pdf](stickers/college-b5-print.pdf) | [college-b5-handcut.pdf](stickers/college-b5-handcut.pdf) |

## 校园纪念章

![校园纪念章正反面渲染](previews/coin.jpg)

通体金色，不上色，靠镜面底和磨砂浮雕区分图案。制版稿为单色矢量图，黑色为凸起的磨砂浮雕，白色为镜面底：[正面](coin/front.svg) · [反面](coin/back.svg)。图稿由 [design.py](coin/design.py) 生成。尚未打样，最细线条能否做出以厂家工艺为准。

## 参考资料

- [南京邮电大学：校园景色](https://www.njupt.edu.cn/17229/list.htm) · [战邮广场启用仪式](https://www.njupt.edu.cn/2022/0930/c53a227307/page.htm) · [战邮广场实景近照](https://cs.njupt.edu.cn/2024/0401/c18787a258741/page.htm)
- [南邮后勤：战邮广场](https://hqjt.njupt.edu.cn/2022/1006/c5000a227653/page.htm) · [南京红色在线：战邮广场地标](https://yht.nanjing.gov.cn/rednanjing/szdt/202504/t20250410_5122394.html)
- 南邮档案馆：[战邮旧址](https://dag.njupt.edu.cn/2014/1031/c1375a16867/page.htm)、[旧址房屋](https://dag.njupt.edu.cn/2014/1031/c1375a16860/page.htm)、[新模范马路校门](https://dag.njupt.edu.cn/2014/1031/c1375a17063/page.htm)
- [南邮图书馆：馆舍风貌](https://lib.njupt.edu.cn/gsfm/list.htm) · [南邮教育发展基金会：仙林校区三好亭](https://jijin.njupt.edu.cn/2023/0504/c14675a240169/page.htm)
- 校园地图参考：[高德地图](https://www.amap.com/search?query=南京邮电大学仙林校区) · [© OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)（ODbL） · [南邮基建处：学生宿舍 K 组团和第四食堂](https://jjc.njupt.edu.cn/2026/0416/c13411a300086/page.htm)

## 许可协议

本仓库中的原创 3D 模型、纪念 PCB 工程、展示架设计与配套脚本均采用 [CC BY-NC-SA 4.0（署名-非商业性使用-相同方式共享 4.0 国际）](LICENSE) 许可协议发布：

- **允许个人免费使用**：可自由下载、打样自用、3D 打印自用，或在保留署名的前提下进行非商业分享与二次修改。
- **禁止商业用途**：未经授权，不得将本仓库文件或打样/打印成品用于任何形式的售卖、商用定制或其他商业盈利行为。
- **相同方式共享**：基于本仓库内容修改后再发布的衍生作品，须继续采用相同的 CC BY-NC-SA 4.0 协议。

注：设计中涉及的南京邮电大学校徽、校名标识及相关第三方地图数据（如 OpenStreetMap ODbL）仍归各自权利人所有。
