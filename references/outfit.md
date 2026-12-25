# 鞋靴、裙裤、袖型与换装

换装用 T06、T25、K01、K02。沿用旧人 V0，先查衣下是否完整，缺失时标明需补区域。分辨编辑器显隐、游戏切换与直接穿脱表演。新衣独立组织，先处理肩肘、领口和摆动，恢复旧装后复查动作与脸。新衣被选作 V1 后，后续局改相对 V1，身份和旧动作持续相对 V0。

已有动作穿插先按[网格穿插检查](gaze.md#已有工程的网格穿插)复现。衣物只需显示或隐藏时查[独立外套](finish.md#表情惯性跟随与独立外套)。

## 1.7 的鞋靴与足趾

在正常头身卡加入 `"boot_form": {}`。四个字段默认都是 1。自动启用下装和高雕依赖，保留已有下装参数。未提供该字段时沿用旧鞋靴。裙装配长靴，裤装配收裤脚的短靴。可先看[琥珀](kohaku-170.json)与[树](itsuki-170.json)。

| 字段 | 范围 | 调整内容 |
| --- | --- | --- |
| toe | 0.83～1.17 | 提高数值会加宽前掌，略微缩短鞋头 |
| instep | 0.87～1.13 | 提高脚背，在鞋头到脚踝的弧面上增加体积 |
| shaft | 0.86～1.09 | 调整靴筒与外侧拼片的高度，短靴变化较小 |
| welt | 0.74～1.28 | 调整鞋底厚度和沿条外扩量 |

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-170.json --diagnostics --out ../review/kohaku17
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-170.json --diagnostics --out ../review/itsuki17
python -X utf8 scripts/gallery.py ../review/kohaku17 ../review/itsuki17 --out ../review/boots.html
```

先看 `boot_pair`、`boot_rear`、`boot_side`。确认内外侧轮廓、鞋头包片和脚踝松量，靴口能容纳小腿或裤脚。再看 `boot_lift`、`boot_bend`、`boot_rise`。抬趾时脚跟稳定，屈膝时鞋跟和前掌保持着地，踮脚时鞋跟抬起。局部近景只显示右靴。上色后再看 `boot_colour`、`boot_turn` 和整身照。

每只靴子有 12 件，包括有内衬的开口鞋面、沿条鞋底、鞋头包片及饰线、靴口及滚边、踝带及滚边、扣件、铆钉、侧片及饰线。扣件嵌入踝带，铆钉嵌入扣座。两组连接都要测到接触，其他靴件穿插会阻止通过。鞋底的对比色沿条应沿两侧绕过鞋头和鞋跟连成一圈，断开会在白模检查时提示。检查 `clay.json` 的 `boot_form`，看七个姿势、两脚支撑和回位。每个姿势测自交、靴间交叠、人体、主下装与靴子的相交，以及两只靴子合计 328 对接缝顶点和 7742 个饰边取样点。鞋面、鞋底独立可编辑，接缝两侧的顶点、连边与蒙皮权重须一一对应。每个姿势另查接缝旁的内衬是否穿入鞋底。GLB 复查按静止时的对应关系追踪由 UV 或材质拆开的顶点，保留拆分副本。查看 `rig-report.json` 里 `surfaces.boots.seam_error_m` 的七个数值，任一姿势超过 0.0001 毫米都会拦下。仅覆盖这些分件与姿势，仍需人工看形体。

含 `boot_form` 的卡片在白模诊断、上色副本、动作副本和交付目录均有转台。上色初稿尚未复验外套清单，暂不显示隐藏外套开关。旧的上色目录可按需用 `python -X utf8 scripts/viewer.py 上色目录` 补建，已有文件不会覆盖。

在 `viewer.html` 点「双靴」，选择人物自身的左脚或右脚。拖动滑块看动作，点「平站」归零，切回「完整」恢复原动画所在帧。转台只显示双靴的局部骨骼变化，未模拟全身重心或布料。导出 GLB 的挥手保持站姿。脚趾骨负责前掌，不含独立脚趾。换成露趾鞋时需要另做足部。

`surfaces.json` 的 `boots` 保存站立、左右抬趾 27°、屈膝 39° 与 78°、踮脚 22° 和回位时，母版与重导入 GLB 的逐件最大位置偏差。单位为米，阈值 0.00001 米。程序临时驱动骨骼，结束后还原时间和姿势。屈膝检查固定脚踝，踮脚检查把前掌移回地面，未制作走路动画或自动落脚系统。

白模检查靴口、裤脚、包头、脚背和足弓，观察抬趾、屈膝、踮脚与回位。可在离线转台点「双靴」分别调整前掌。核对 24 件和 GLB 七姿势往返。鞋面随脚趾骨弯曲，露趾款需要另做脚部。旧卡沿用原有鞋靴。

## 1.6 的裙摆与屈膝

沿用旧卡时无需改动。正常头身卡中的 `lower_form` 会开启新的下装结构和三级人体基础层。传空对象时采用中间款式。裙装和裤装使用不同字段，切换款式时同时替换该组。先从[琥珀的星轨裙](kohaku-160.json)或[树的交领长裤](itsuki-160.json)开始。

| 款式 | 字段 | 范围 | 看哪里 |
| --- | --- | --- | --- |
| orbit、haori | release | 0.72～1.28 | 越大，长褶越靠近腰线展开 |
| 裙装 | bias | −1～1 | 褶线向左右偏转，默认 0 |
| 裙装 | swell | 0.72～1.28 | 褶峰与褶谷之间的高差 |
| 裙装 | drop | 0.58～1.35 | 下摆沿周向的起伏，整体拖尾另用 silhouette.train |
| trousers、gi、courier | knee | 0.76～1.26 | 膝窝和膝侧斜褶 |
| 裤装 | crease | 0.68～1.35 | 前后裤线和外缝 |
| 裤装 | stack | 0.70～1.32 | 靴口上方的堆褶 |
| 裤装 | calf | 0.60～1.32 | 小腿段松量，腿本身的粗细仍用 physique.calf |

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-160.json --diagnostics --out ../review/kohaku16
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-160.json --diagnostics --out ../review/itsuki16
python -X utf8 scripts/quality.py status ../review/itsuki16
```

1. 先看整身的 drape 和 bend，再看独立下装的 lower_front、lower_back 和 lower_edge。两道滚边要沿着起伏连续贴合，里层略低于外裙。裤腿在膝前保留弧度，膝后有压褶，脚口要先收进靴子。再看 lower_bend、lower_reverse 的 78° 屈膝。上色后用 lower_colour 和 lower_turn 复看前后片。
2. `clay.json` 的 `lower_form.poses` 检查正立、双膝 39°、双膝 78°、左膝 39°、右膝 39° 和回位。测双层衣片的厚度、自交、分件之间和贴身层的穿插。星轨裙的 13 段饰线首尾相接，检查它们与裙面、里层和滚边的接触，饰线彼此的碰触另看近景。两道滚边共测 2600 个内侧点到裙面的有向距离。穿入、悬离过远或缺件都要返修。perform 和交付重开还会测试 49 帧的裙摆运动。动作采用蒙皮和烘焙形态，无实时布料解算。
3. 在可编辑母版选择 SM_Trousers。左右 KneeFlex 分别由同侧 shin 的局部四元数驱动，按原骨架的屈膝轴从 0° 到 78° 补形。每侧取 21 圈截面与静止时同一圈的投影面积比较。屈膝测试要求每圈至少保留 89%，同时检查最大值、里层方向和另一侧是否跟动。百分比描述截面，不代表整条腿的体积。变换轴向、改成欧拉旋转、改拓扑或另做极限动作后需重新绑定和验证。
4. GLB 含两套膝部目标形态以及原挥手片段中它们的零权重。Blender 驱动关系保存在 .blend。导出验证会读取实际位置偏移，允许 UV 拆点和稀疏存储。单侧屈膝和双侧屈膝是验收姿势。自制新动作时保留母版，在目标帧烘焙形态并重验。普通挥手之外的整套动作、鞋靴与裤脚之间的全部接触、任意体型和极限姿势仍需单独检查。

先用白模隔离下装，检查前后片、里层、滚边和裤脚。复核左右单膝、双膝 39° 和 78° 以及回位。上色后再看滚边和褶影。裤装母版的左右屈膝补形有独立驱动，GLB 保留形态，额外动作需烘焙和复验。旧卡沿用原版下装。

## 1.5 的袖型与弯肘

按造型选择[琥珀的短外套](kohaku-150.json)或[树的宽袖](itsuki-150.json)。只在新建或获准重建时从卡片起步。

正常头身的设计卡可加 `sleeve_form`。填写空对象即可使用四项默认值 1，同时启用高雕基础层。旧卡不加时沿用原袖型。比较时先保持手臂粗细、臂长和袖形不变，每次只改一项。

| 参数 | 范围 | 检查位置 |
| --- | --- | --- |
| cap | 0.64–1.28 | 从正面和背面看肩峰、腋下斜褶和袖窿缝线 |
| elbow | 0.83–1.13 | 弯肘内侧的压褶和肘尖外侧的体积 |
| gather | 0.67–1.32 | 袖箍上方收褶的起伏 |
| fullness | 0.62–1.37 | 前臂外侧的垂量与袖口前的收束 |

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-150.json --out ../review/kohaku15 --diagnostics
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-150.json --out ../review/itsuki15 --diagnostics
python -X utf8 scripts/gallery.py ../review/kohaku15 ../review/itsuki15 --out ../review/sleeves.html
```

先看正侧背与 panel，再看正肩 cap_front、后肩 cap_back、后袖口 gather、弯肘内侧 compression 和外侧 extension。琥珀共 56 张白模，树 52 张。启色后看 sleeve_fold 和 sleeve_band。深色布料在背光下容易丢失浅褶，同时核对白模的剪影。袖箍内壁与袖管末圈重合，两个物体可以分开修改。调整时同步更新两圈和内衬。

`clay.json` 的 `sleeve_form.frames` 检查内衬朝向、厚度、每侧 38 个袖窿配对和 36 个袖口配对、袖身和袖箍的自交与相交。逐帧比较肘区 22 圈与各自静置时的截面积，另在第 1、11、19、23、29、49 帧检查手臂间距和交叠。第 49 帧必须回位。带诊断的白模和启色版会各自对照导出文件中的补形曲线。切换外套时 Blender 保留隐藏的袖管，GLB 只导出可见部分。恢复后复查每路动画。

右袖的 `SleeveFlex` 是按本段 49 帧挥手烘焙的形态键。手工重做动作、改变骨架、换侧或制作其他衣服时，请重做对应补形并重新检查。没有通用的动作驱动或实时布料求解。检查结果只覆盖这套结构、给定时点和受测姿势。

用 `sleeve_form` 调肩峰、压褶、收褶和前臂松量。白模先看袖窿前后、腕口与肘窝内外侧。核对 49 帧接缝、内衬、肘部截面与回位。上色后看袖箍、袖扣与弯肘。右袖补形只针对示例挥手，其他动作需重做并复核。外套隐藏时 GLB 应少一路补形，恢复后核对所有通道。

## 给已有礼裙添加两组独立附件

```powershell
python -X utf8 scripts/atelier.py wardrobe ../review/lady-color/character.blend --palette midnight --size 850 --samples 14 --out ../review/night
python -X utf8 scripts/atelier.py wardrobe ../review/lady-color/character.blend --palette apricot --no-render --out ../review/day
```

从兼容的上色分件版开始。示例假设已用 develop 生成 lady-color 目录。两种配色分别从同一份基准制作。保留角色的手调结果，避免用 rebuild.json 重建。输入应在模板空间内，有原始的 22 骨骨架、设计记录、关键裙面、袖口和靴子，外图已打包。重复安装、关键部件缺失、部分顶点数或面数变化会被拒绝。即使数量一致，人体改形、换拓扑或新动作仍可能穿插，需逐角度检查。

- `10   ATELIER` 包含罩裙、刺绣、珠饰和袖口。`11   ATELIER` 包含靴饰，长发时带附加卷发，有发饰时带装饰。各自在大纲视图切换显示器和相机图标，必要时从筛选器打开。都关闭可恢复原装。GLB 保存全部开启的状态，集合开关留在 Blender 里。
- `before.json`、`after.json` 记录网格、动作和材质等字段。`outfit.json`、`states.json` 记录新增件和五次可见状态检查。`base-report.json` 比对输入和重开后所有旧蒙皮网格、静置顶点和权重、逐帧骨骼与表情。`rig-report.json` 另查新工程和 GLB。两者通过后才生成 `report.json`。
- 默认除六张角色视图外还渲染 `base` 原装、`detail` 只开第二组与 `restored` 恢复两组。与 `hero` 同角度复核。加 `--no-render` 只跳过渲染。这是集合显隐，没有布料模拟、通用裁衣或穿脱动画。

仅当 outfit 为 gown 或旧版礼裙时才可叠加罩裙。加装时，从最新手改的分件工程用 wardrobe 生成两组独立附件。不要用设计卡重建手改版。检查原件保护、穿插、关掉附件和恢复后的画面。不要把显隐当作物理穿脱。
