# 视线、手掌与裙摆 · 1.8

## 先分清两种任务

- 新建正常头身角色时按原画选择 `gaze_form`、`palm_form`、`drape_form`。这三组可以分别启用。未填写的组不会自动改变旧卡。它们只适用于 `style: anime`，每组用空对象可以启用默认参数。
- 返修已有 Blender 工程时先核对对象名、可见性、原动作与风险帧。用 `layercheck` 做改前和改后对比。在工程副本中保留原骨架、顶点顺序、蒙皮和可关闭的修改层。外部角色的眼球、手掌、裙摆需要根据其拓扑单独制作。设计卡不会被直接套到外部工程。

正常头身新角色需要眼神、手掌和裙摆细节时，参考[琥珀](kohaku-180.json)、[树](itsuki-180.json)和[视线与衣褶检查](gaze.md)。按需开启 gaze_form、palm_form 和仅裙装可用的 drape_form。按角色本人左右检查正视、右上、左下、单眼试动与回位。观察拇指根到掌弓、指根和腕部的连续性，对比左右掌心和半握。检查裙片提拉是否顺着受力向下释放，弯腿后检查内衬与滚边。已有外部模型按原拓扑单独适配，保留母版和原有动作。

## 白模示例

先按[新建说明](intake.md#新建前记录用途和标准)为各自的任务准备记录，再在技能目录下运行。预览内置卡可用 `--example` 替换 `--task ../task.json`。各输出路径使用尚未存在的新目录，运行环境与[运行说明](run.md)相同。

```powershell
python -B -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-180.json --diagnostics --size 896 --samples 10 --out ../review/Kohaku
python -B -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-180.json --diagnostics --size 896 --samples 10 --out ../review/Itsuki
python -B -X utf8 scripts/gallery.py ../review/Kohaku ../review/Itsuki --out ../review/compare.html
python -B -X utf8 scripts/quality.py status ../review/Kohaku
```

在 `review.html` 比较同机位的正视、右上、左下和回位，再看掌心、虎口、半握、下摆内外层和屈膝。用 `viewer.html` 看一级动作层和独立的三级人体高雕对照。两份样例为成人原创练习角色，分别穿裙装和长裤。保留可编辑的 `character.blend`。中性 GLB 只用于诊断。技术检查通过后仍需审阅比例、造型和动作，保持形体验收流程。

## 可选参数

在[琥珀卡](kohaku-180.json)中找到这三组，按需求调整。穿长裤时可从[树的卡](itsuki-180.json)开始。

| 参数 | 范围 | 默认值 | 观察位置 |
| --- | --- | --- | --- |
| `gaze_form.horizontal` | 0.72–1.08 | 1 | 水平移动幅度，检查内外眼角 |
| `gaze_form.vertical` | 0.74–1.09 | 1 | 上下移动幅度，检查上下眼睑 |
| `gaze_form.catchlight` | 0.72–1.00 | 1 | 主光点相对虹膜的跟随比例 |
| `palm_form.arch` | 0.62–1.24 | 1 | 拇指根、小指侧与掌心凹面 |
| `palm_form.pads` | 0.60–1.25 | 1 | 四个指根的软组织与错落位置 |
| `palm_form.lines` | 0.35–1.20 | 1 | 三级高雕指根和近腕部的浅褶 |
| `drape_form.pull` | −1–1 | 0 | 负值偏人物右侧，正值偏左侧，零为双侧均衡 |
| `drape_form.fan` | 0.60–1.20 | 1 | 两侧受力位置附近斜向褶线的强弱 |
| `drape_form.scallop` | 0.64–1.22 | 1 | 自由裙缘的细小起伏 |

`palm_form` 补齐 `hand_form`，保留显式指定的手型和指甲参数。掌弓先在控制网格成形，再雕刻二级细节。检查张手和半握时的指蹼、虎口、指腹和甲缘，左右都要看。

`drape_form` 补齐 `lower_form`，只用于 `orbit` 和 `haori`。主裙、内层、镶条和滚边基于同一条受力曲线生成，保留独立网格。先调大褶的起点和体积，再确定单侧提拉与下摆起伏。检查静置、双膝 39° 和 78°、单侧 39° 和回位。屈膝是临时检查姿势。褶皱由造型和蒙皮控制，未做布料动力学。

## 视线编辑与复核

`gaze_form` 补齐 `blink_mode` 为 `occlusion` 和相应的脸部曲面。Blender 骨架对象的自定义属性 `GazeX` 和 `GazeZ` 控制双眼，范围均为 −1 到 1。水平正值向角色本人的左侧，垂直正值向上。用 `GazeX.L`、`GazeZ.L`、`GazeX.R`、`GazeZ.R` 做单眼偏移。偏移与双眼值相加后限幅。母版双眼已有关键帧，编辑时复制动作，避免在原动作上试改。

- 第 1 帧正视，第 6 帧看向右上，第 16–22 帧居中眨眼，第 31 帧看向左下，第 49 帧回正。先看双眼关系，再看局部。眼白、上下睑和移动眼片分开，眼片沿眼窝移动，主光点可以略慢于虹膜。
- 转台点「看向右上」「看向左下」可跳到对应帧。拖动滑块时暂停并切到面部，闭眼时会暂时使用睁眼帧。点「恢复动作」回到原帧和眼位。手动预览不写回工程。GLB 保存形态目标和烘焙曲线，Blender 驱动关系与自定义控件留在母版。
- `clay.json` 中的 `gaze_form` 记录 49 帧驱动误差、21 个时点的分层与遮挡、20 组单眼试动。导出诊断另读取 GLB 的 180 条视线通道，在两次移动期间的 78 个非整数帧上，比较 18 个眼部网格相对头部的位置。误差记录在 `surfaces.json` 的 `gaze`，单位为米，容差为 0.00001 米。眨眼遮挡另测 27 个时点。
- 手调新表情、快速扫视、极端斜视与眨眼重叠时需单独检查。自动检查围绕内置动作与指定试姿，未覆盖任意动作、刘海遮挡或审美判断。脸部近景只用白模光影，观察虹膜轮廓时可旋转光照方向或换一侧看。

## 已有工程的网格穿插

例如低头时发梢穿领，选择实际发束与领口物件，对比起点、危险姿势前后和回位。相邻整帧看不到的短暂穿插，用同一组子帧复测。

只读检查信任来源的本地 `.blend`。以下对象名来自琥珀白模。换用外部工程时先读出该文件的真实网格对象名。每个对象名分别写一个参数。每条命令选择 `--frames` 或 `--range` 中的一种。

```powershell
python -B -X utf8 scripts/atelier.py layercheck ../review/Kohaku/character.blend --mesh SM_Skirt --mesh SM_Underhem --mesh SM_HemBinding0 --mesh SM_HemBinding1 --range 1 49 --out ../review/skirt-motion
python -B -X utf8 scripts/atelier.py layercheck ../review/Kohaku/character.blend --mesh SM_Skirt --against SM_Body --pairs-only --frames 1 19.5 31 49 --out ../review/cloth-body
```

- 默认检查每个主网格自身及主网格两两之间。加 `--against` 时只跨两组配对，保留主组自交检查。加 `--pairs-only` 跳过自交。可用来查发梢与飘带、手与道具。不同组不要重复同一对象。
- `--range` 包含首尾两个整数帧。怀疑两帧之间穿过时，另用 `--frames` 指定小数帧。只查当前视图层中可见且可渲染的实际网格。几何采用视口求值，依赖已生成的网格和可用缓存，纯曲线、实例和未应用的程序化实例需先在副本确认。
- 打开 `index.html` 看受影响的帧与分件，查 `layers.json` 取三角形索引和源文件摘要。坐标以世界原点为基准，按场景单位折为毫米，标记首对三角形的近似中心。分件内部共享顶点的三角形对会跳过。检测结果包含有意贴合的可能，完全包裹且表面未交叉的情况可能漏检。
- `clear` 返回码 0，表示采样时刻未检出相交。`intersections` 返回码 2，报告保留供复查。参数错误也可能返回 2，批量调用时以新目录中的 `layers.json` 和 `status` 为准。缺失、隐藏、空网格、整体坍缩、重复对象或帧号越界会报错。修正后用相同的对象、帧号和单位在新目录重测。
