# 南邮仙林校园浮雕与纪念 PCB

这里收录了南京邮电大学仙林校区战邮广场图腾柱的 3D 模型，以及四款以校园地标为主题的纪念 PCB。四款 PCB 背面只保留各自的地标图案和名称，正面共用一张仙林校区地图。

[在 Releases 下载完整工程](https://github.com/liuhuayaxi/njupt-campus-relief/releases/latest) · [查看模型渲染图](previews/totem-render.jpg) · [查看正面地图](previews/pcb-front.png)

![四款 PCB 背面：战邮图腾柱、图书馆、南大门和三好亭](previews/pcb-backs.jpg)

## 战邮图腾柱 3D 模型

| 文件 | 用途 |
| --- | --- |
| [Blender 源工程](models/zhanyou-totem.blend) | 用 Blender 5.2 打开。柱脚、柱身、转角铭板、16 块浮雕和信鸽可独立编辑；题刻已转为网格。 |
| [GLB](models/zhanyou-totem.glb) | 带材质的通用交换格式，单位为米。 |
| [USDZ](models/zhanyou-totem.usdz) | 可用 macOS 或 iOS 的快速查看旋转预览。 |
| [200 mm STL](models/zhanyou-totem-200mm.stl) | 单色打印模型。按毫米导入，总高 200 mm，约 1:50；切片时留意薄翼尖、鸟喙和悬垂处。 |

[浮雕和题刻细节](previews/totem-details.jpg)。模型按公开报道的约 10 m 总高复原，从柱脚到信鸽翼尖，不包含广场圆台和校歌墙。四面纪年及图案以视觉复原为主，其中 1958、2005 两面的方位及配对尚无近照确认。

## 纪念 PCB

| 款式 | 嘉立创EDA专业版工程 | Gerber 制板包 |
| --- | --- | --- |
| 战邮图腾柱 | [zhanyou-totem.epro2](pcb/zhanyou-totem.epro2) | [Gerber ZIP](pcb/gerber/zhanyou-totem-gerber.zip) |
| 仙林图书馆 | [xianlin-library.epro2](pcb/xianlin-library.epro2) | [Gerber ZIP](pcb/gerber/xianlin-library-gerber.zip) |
| 仙林南大门 | [xianlin-south-gate.epro2](pcb/xianlin-south-gate.epro2) | [Gerber ZIP](pcb/gerber/xianlin-south-gate-gerber.zip) |
| 仙林三好亭 | [xianlin-sanhao-pavilion.epro2](pcb/xianlin-sanhao-pavilion.epro2) | [Gerber ZIP](pcb/gerber/xianlin-sanhao-pavilion-gerber.zip) |

在嘉立创EDA专业版导入对应的 `.epro2` 文件即可编辑。四款板框均约 61.09 × 88.98 mm。背面丝印已做镜像，图腾柱款竖读，其余三款横读。制板时按款式选择对应的 Gerber ZIP，逐款上传。

这是装饰性裸板设计，正面的焊盘和封装用于表现校园地图。已核对底层丝印与 Gerber 图形；未实物打样。PCB 底稿署名：CY。

## 参考资料

- [南京邮电大学：校园景色](https://www.njupt.edu.cn/17229/list.htm) · [战邮广场启用仪式](https://www.njupt.edu.cn/2022/0930/c53a227307/page.htm) · [战邮广场实景近照](https://cs.njupt.edu.cn/2024/0401/c18787a258741/page.htm)
- [南邮后勤：战邮广场](https://hqjt.njupt.edu.cn/2022/1006/c5000a227653/page.htm) · [南京红色在线：战邮广场地标](https://yht.nanjing.gov.cn/rednanjing/szdt/202504/t20250410_5122394.html)
- 南邮档案馆：[战邮旧址](https://dag.njupt.edu.cn/2014/1031/c1375a16867/page.htm)、[旧址房屋](https://dag.njupt.edu.cn/2014/1031/c1375a16860/page.htm)、[新模范马路校门](https://dag.njupt.edu.cn/2014/1031/c1375a17063/page.htm)
- [南邮图书馆：馆舍风貌](https://lib.njupt.edu.cn/gsfm/list.htm) · [南邮教育发展基金会：仙林校区三好亭](https://jijin.njupt.edu.cn/2023/0504/c14675a240169/page.htm)
- 校园地图参考：[高德地图](https://www.amap.com/search?query=南京邮电大学仙林校区) · [© OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)（ODbL） · [南邮基建处：学生宿舍 K 组团和第四食堂](https://jjc.njupt.edu.cn/2026/0416/c13411a300086/page.htm)
