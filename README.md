# Character Atelier · 角色制作工坊

在本地 Blender 中制作和返修日系角色的 Codex Skill。**当前源码 v1.13.0** 新建先确定用途、画风和质量目标，再做白模。所有新生成的单角色预览使用同一套[离线角色审阅室](references/delivery.md#统一审阅室)。左边查看角色，右边对照原画、定位部位、标记问题。点击问题可回到记录视角，清单可复制或导出。

**按任务查阅**　从[角色任务入口](SKILL.md)判断本轮目标。比如只改刘海，先读[发型指南](references/hairmesh.md)，确实需要改造型时再用[三视图计划](references/three-view.md)。[本地执行与章节索引](references/run.md)保留旧入口。升级时一起更新 `SKILL.md`、`agents`、`references`、`scripts`、`assets` 和 `docs/material-engine-handoff.md`，避免只替换入口导致链接失效。

**多任务共用本机 Blender**　先并行看图和准备修改，再由一人汇总同版改动、统一出图。使用新版入口、共用同一用户主目录的工作区会自动排队，轮到时才启动离线后台 Blender。旧版本、手动打开的窗口和绕开入口的命令不受控制。见[离线后台与多任务](references/run.md#离线后台与多任务)。

**两类常见返修**　[抬手时肩膀瘪了、手指像没碰到物体](references/rig-deformation.md) · [刘海像一块板、转头时遮眼或闪黑边](references/hairmesh.md)。这两份指南沿用现有白模和动作审阅流程，分别附有 YILING0013 的 [character-rig-craft](https://github.com/YILING0013/character-rig-craft) 与 Lynays 的 [Tressform](https://github.com/Lynays/tressform) 原文链接。无需另装这两个项目。

**可选的 [Sculta 本地配件工具](references/sculta.md)** 可以按毫米试做腰扣、金属环等独立硬件。预览后按原画和三视图计划装进角色副本，保存重开并回到白模复核。未配置时仍可照常使用 Blender。人物、服装变形、表情与动作继续留在 Blender。

使用新流程请按[试用说明](#试用)安装当前源码。角色交付目录中双击 index.html 或 viewer.html 即可查看，无需启动服务器。旧包保留原版页面校验，旧审阅记录仍须符合现行证据规则。

v1.8.1 改进了中文需求检索、局部修改的范围保护、审阅证据和 Blender 兼容性。[下载与版本检查](#试用) · [本轮验证结果](docs/Requirements%20Analysis%20Collection.md)

v1.8.0 增加双眼视线、掌弓与指根塑形、裙摆受力控制，以及面向已有工程的逐帧网格穿插检查。保留可编辑母版，先看白模。

[后续开发方向](docs/future-development.md)记录了底模复用、动作驱动修形等六项候选改进。

## 第一次使用

可以直接说“用 $character-atelier 按这张图帮我做个角色”。如果用途、画风或最在意的效果还不清楚，助手先用日常语言询问。比如“在第三人称游戏里跑，想要动画那样的分块明暗和细描边，背面要一眼能认出来，抬手别遮住脸”。说过的信息无需重复，具体怎么检查由助手负责。

**Q 版和正常头身都能选三渲二、柔光插画、手办质感或其他明确画风。** 每阶段都会带着同一个可见目标复核。三渲二白模保留四张正交明暗与描边试渲。试渲用于找造型问题。正式游戏着色器与实机验证尚未实现，见[Unity、UE、Blender 材质交接](docs/material-engine-handoff.md)。

**[固定透视与动作预演](references/clay.md#固定透视与动作预演)**　新建近景看脸，游戏和动作任务用同一机位看静置与动作。三渲二再对照一张同帧试渲。改版后机位固定，打开 `three-view.html` 看改前与本版。普通静态任务不增加渲染，老工程可选用。制作游戏或动作任务的 Agent 要在 `brief.py` 写 `--action-test`，已有任务与交付仍按原记录读取。

在灰白、无贴图的模型上，助手会对照原图找差异、改形、用相同角度复查。你只要说有没有更接近心里的角色。想看进度随时可以要预览。即使觉得好看，缺图、动作测试失败或关键造型不符也不能放行。旧模型局改仍从原件和修改范围开始。

**每个优化版本**，Agent 都要打开 `three-view.html`，逐面对照原画、首版、改前和本版。再回查开工时的用途、画风、质量标准和专项指南，报告达标项与剩余差距。用 `threeview.py review` 输出 5～10 个有证据的优化点。在 `issues.html` 查看优先级与保护范围，`issues.json` 供下一轮计划选取一项。缺面必须标推断。既有正式交付不变，尚未执行的旧计划需要先补复盘。

同一任务再次运行 `create` 需要先制定计划。保留任务旁的 `.three-view.json` 及历版审阅目录。手动返修可用 `clay --plan` 复测。见[三视图优化与复测方法](references/three-view.md#三视图优化)。现有安装不会因仓库更新自动替换。

命令行新建先按[任务记录](references/intake.md#新建前记录用途和标准)保存各自的 `../task.json`。下文各卡是独立示例，改用自己任务的记录和设计卡。只想预览内置卡时，可将 `--task ../task.json` 换成 `--example`，示例不能继续启色或定稿。

## 从视线到裙摆

| 右上视线 | 左下视线 | 张手掌心 | 裙摆与滚边 |
| --- | --- | --- | --- |
| ![琥珀向右上看](docs/180-right.png) | ![树向左下看](docs/180-left.png) | ![掌弓与指根](docs/180-palm.png) | ![琥珀前片](docs/180-skirt.png) |

从[琥珀的裙装](references/kohaku-180.json)或[树的长裤](references/itsuki-180.json)开始。双眼可一起转向，也能单独微调。检查转台可手动控制视线、恢复动作和比较静置高雕。先核对眼睑对虹膜的遮挡，再看掌弓和半握手，最后比较静置与屈膝时的裙摆、内衬和镶条。

```powershell
python -B -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-180.json --out ../review/Kohaku --diagnostics
python -B -X utf8 scripts/quality.py status ../review/Kohaku
python -B -X utf8 scripts/atelier.py layercheck ../review/Kohaku/character.blend --out ../review/Skirt --mesh SM_Skirt --mesh SM_Underhem --frames 1 19.5 49
```

设置 `BLENDER_EXE` 或把 Blender 加入 PATH。输出目录必须未使用。先看 `review.html` 的同机位图，再用 `viewer.html` 旋转和拖动。旧版设计卡默认不启用新控件。查看[参数范围、动作帧和外部网格检查](references/gaze.md)。

**检查范围**　视线复核包括 49 帧驱动、21 个几何时点和 20 组单眼试动。诊断 GLB 另核对 180 条视线曲线和 78 个非整数帧的眼部表面。导出的是形态目标和采样动作。Blender 自定义驱动保留在母版。网格检查只覆盖所选对象的采样时刻。外部角色返修需要单独适配原网格，交付质量仍需美术复核。

**开发者测试**　运行 `python -B -X utf8 -m unittest discover -s scripts -p "test_*.py"`。在仓库根目录可用 `python -B -X utf8 tools/check-layercheck.py` 验证含子帧的动态网格。运行 `python -B -X utf8 tools/check-replay.py` 检查局改、撤回、整体平移和左右互换。眼型与服装测试使用独立的临时角色。视线往返测试会重读白模和诊断 GLB，再比较 25 个眼位。Node 测试读取真实 GLB 和动画混合器，使用模拟的界面和绘图环境。

```powershell
python -B -X utf8 scripts/blender_slot.py tools/check-gaze.py -- ../review/eyes.jsonl
python -B -X utf8 scripts/blender_slot.py tools/check-palm-drape.py -- ../review/folds.json
python -B -X utf8 scripts/blender_slot.py tools/check-gaze-exchange.py -- ../review/aims.json ../review/Kohaku
node tools/check-gaze-viewer.cjs ../review/Kohaku
```

**原有能力**　正常头身保留 52 骨骨架、独立指骨和三级多分辨率人体雕刻，Q 版保留 22 骨骨架。可以按正面图标定比例，组合五种发型与五套衣装。支持鼻唇精修、闭眼遮挡、分层短发、弯肘袖褶、裤腿和前掌补形。形体验收后可分件展开 UV、制作基础色、增加表情与跟随、切换外套或局部返修。已复核作品可交付可编辑工程、GLB、离线图册、转台和恢复点。

**发型工作流**　白模阶段先定主剪影，再分层制作。按[分层发束流程](references/hairmesh.md)用 `hairmesh` 生成独立导线工程和普通网格副本，用 `haircheck` 检查指定帧。导线编辑和烘焙需要另装 HairMesh 1.2.0。普通网格、穿插检查和原有角色命令可独立使用。仓库不含第三方插件或私人角色资产。开发回归可设置 BLENDER_EXE 后运行 `python -B -X utf8 tools/check-hairmesh.py`。

**升级提醒**　create 默认先出白模。旧卡继续支持，原有彩图和材质版 GLB 移到 develop。制作者逐项复核基础白模、精修形体和拓扑分件之后才可启色。--diagnostics 允许提前用中性材质测试 GLB 往返。旧项目的 inspect、finish、wardrobe、compact 和 replay 仍可单独使用。

| 肩胸与手臂 | 指节与甲缘 | 抬臂时的袖褶 | 长发末端 |
| :---: | :---: | :---: | :---: |
| ![Kaito 锁骨与肩胸](docs/09-clavicle.png) | ![Akane 手部](docs/09-nails.png) | ![Nagi 右肘](docs/09-elbow.png) | ![Mizuki 发梢](docs/09-tips.png) |

以上四张图直接来自白模检查。先看轮廓与体块，再决定哪些细节需要加强或收敛。

## 检查鞋靴与着地

| 琥珀的长靴 | 保持前掌与鞋跟着地 | 树的短靴抬趾 | 踮脚 |
| :---: | :---: | :---: | :---: |
| ![长靴与开口内衬](docs/170-tall.png) | ![屈膝时的踝部](docs/170-bend.png) | ![前掌独立弯曲](docs/170-toe.png) | ![后跟离地](docs/170-rise.png) |

选择[琥珀](references/kohaku-170.json)或[树](references/itsuki-170.json)，用 `boot_form` 调整鞋头、脚背、筒高和底厚。在离线转台点「双靴」可以单独抬起左脚或右脚的前掌，也可以拖动滑块，试屈膝和踮脚。两份白模的踮脚后跟离地分别约 44.11 和 45.50 毫米。这些检查使用母版和重导入的 GLB，诊断动作不会写入挥手动画。详见[鞋靴与足趾](references/outfit.md#17-的鞋靴与足趾)。

开发者可通过 `scripts/blender_slot.py` 依次运行 [34 组配置检查](tools/check-boots.py)、[逐度动作检查](tools/check-boot-motion.py)、[故障注入测试](tools/check-boot-faults.py)和[鞋跟透光测试](tools/check-boot-light.py)。入口会自动传入 `--factory-startup --disable-autoexec`。在 `--` 后提供外部新 JSON 路径，后三项再追加含 `.blend` 和 `.glb` 的白模目录。透光测试从八个方向检查母版和重导入的靴底，同时模拟把鞋面抬高 0.35 毫米作为对照。逐度检查覆盖左、右抬趾各 27 个角度、踮脚 22 个角度、屈膝 78 个角度和每次回位。

## 先看下装白模

| 琥珀的星轨裙 | 主裙、滚边和里层 | 树的裤腿后侧 | 双膝弯曲 78° |
| :---: | :---: | :---: | :---: |
| ![主次裙褶](docs/160-skirt.png) | ![两道滚边](docs/160-hem.png) | ![裤脚堆褶](docs/160-trousers.png) | ![膝窝压褶](docs/160-knee.png) |

[琥珀](references/kohaku-160.json)的裙褶从不同高度展开，里层沿下摆露出。两道滚边在六个测试姿势中与主裙的最小距离约为 0.34 毫米。[树](references/itsuki-160.json)的左右裤腿能跟随各自的小腿骨补形，弯曲 78° 时两侧最小截面积均保留约 96.9%。这些数字来自上述两套样例。可用 `lower_form` 单独调整裙摆或裤型，旧卡继续沿用原来的造型。

[裙摆与屈膝](references/outfit.md#16-的裙摆与屈膝)说明了每个参数和复查步骤。屈膝用于验收，导出的挥手动画保留原来的站姿。Blender 母版包含双膝驱动，GLB 保存相应的形态数据。

开发者可以用 [屈膝往返测试](tools/check-knee-exchange.py) 将 GLB 重新导入 Blender，显式设置左右膝权重，比较八组角度和回位时的裤腿表面。1.6 树的白模与上色版最大双向近邻距离均小于 0.0005 毫米。保持双膝弯曲 78°，故意关掉两侧补形后偏差约为 14 毫米。这项测试不依赖游戏引擎。

## 弯肘时的袖子

| 琥珀的袖山 | 树的袖口 | 琥珀弯肘 | 树的袖箍 |
| :---: | :---: | :---: | :---: |
| ![前肩与袖窿](docs/150-cap.png) | ![袖口收量](docs/150-gather.png) | ![弯肘内侧压褶](docs/150-elbow.png) | ![袖口分色](docs/150-band.png) |

[琥珀](references/kohaku-150.json) 的短外套偏合身，[树](references/itsuki-150.json) 的前臂留量更宽。两张卡都可以单独调整袖山、肘部、袖口和前臂。挥手时右袖会随肘部弯曲补形。两套样例在这段动作里最窄处的截面积分别保留约 89.2% 和 88.9%。外套脱下时这路动画随袖管一起隐藏。详见[袖型与弯肘](references/outfit.md#15-的袖型与弯肘)。

## 从掌心到指尖

| 树的虎口 | 琥珀的指甲 | 琥珀的半握 | 树的左手 |
| :---: | :---: | :---: | :---: |
| ![掌垫和虎口](docs/140-palm.png) | ![连续的指尖与甲床](docs/140-nails.png) | ![从掌心看弯指](docs/140-grip.png) | ![左手转角](docs/140-left.png) |

[琥珀](references/kohaku-140.json) 手指较长，拇指朝掌心多转一点。[树](references/itsuki-140.json) 手掌较大，指间张开，甲床较短。使用 `hand_form` 可独立调整这些特征。检查会在副本里让十指从张开经过中间姿势到半握，测量指腹厚度和指尖移动，再核对动作层与雕刻层。详见[双手与握姿](references/hands.md#14-的双手与握姿)。

## 从后颈看短发的层次

| 琥珀的内层 | 后脑与衣领 | 耳侧和月牙 | 茜的反向偏梳 |
| :---: | :---: | :---: | :---: |
| ![琥珀的短发内层](docs/130-core.png) | ![琥珀白模的发尾](docs/130-nape.png) | ![琥珀右侧发夹](docs/130-temple.png) | ![茜的后发](docs/130-akane.png) |

[琥珀](references/kohaku-130.json) 和 [茜](references/akane-130.json) 各用 34 个可单独编辑的网格塑造后发与鬓角。用 `bob_layers` 调节发尾高低、偏梳、外层间距和鬓角厚度。保留头顶、刘海和原来的眨眼机制。交付前检查发根与头顶是否实际相接，再看两侧耳饰和发尾是否碰到衣领。详见[分层短发](references/bob.md#13-的分层短发)。不加此选项的旧卡保留原来的结构。

## 眼皮盖住虹膜的过程

| 睁眼 | 半闭眼 | 即将闭合 | 斜侧闭合 |
| :---: | :---: | :---: | :---: |
| ![琥珀睁眼](docs/120-lid_open.png) | ![琥珀半闭眼](docs/120-lid_half.png) | ![琥珀即将闭合](docs/120-lid_late.png) | ![琥珀斜侧闭合](docs/120-lid_seal.png) |

[琥珀](references/kohaku-120.json) 和 [树](references/itsuki-120.json) 使用 `"blink_mode": "occlusion"`。瞳孔保持原有形状，随着眼皮滑下，高光逐渐被遮住。白模共 42 张审阅图。工具在 27 个时点检查眼部，并在 Blender 和重新导入的 GLB 之间核对 18 个帧间位置。详见[眼睑遮挡](references/face.md#12-的眼睑遮挡)。旧版设计卡继续沿用原方案，仍可核验 1.0 和 1.1 的交付包。

## 鼻唇和眼睑的白模检查

| 单独看鼻唇 | 唇颏侧影 | 半闭眼 | 闭眼 |
| :---: | :---: | :---: | :---: |
| ![琥珀的面部曲面](docs/110-skin_lips.png) | ![去掉描线的侧影](docs/110-skin_profile.png) | ![琥珀的半闭眼](docs/110-lid_half.png) | ![琥珀的闭眼](docs/110-lid_shut.png) |

在正常头身的设计卡中设置 `face_form`，即可分别调节眉弓、眼睑、鼻翼、唇峰、上下唇与颏部。去掉描线的面部和三张眼睑特写纳入 37 张白模审阅。可从 [琥珀](references/kohaku-110.json) 或 [树](references/itsuki-110.json) 开始，详见 [操作与限制](references/face.md#11-的头脸白模与动态眼睑)。不加这个字段时保留原有形体。新版本继续验证 1.0 交付包。

## 从造型开始

| 示例卡 | 造型 |
| --- | --- |
| [Kohaku](references/kohaku-13.json) | 171 cm · 约 7.38 头身，短发、雀斑、月牙发夹和星轨裙 |
| [Ruri](references/ruri-10.json) | 164 cm · 7.08 头身，高马尾与垂铃、宽袖交领、后长裙摆 |
| [Itsuki](references/itsuki-10.json) | 187 cm · 7.84 头身，发髻与簪、平眉、交领短衣与长裤 |
| [Kaito](references/kaito-09.json) | 183 cm · 7.7 头身，宽肩、方下颌、浓眉与狭长眼 |
| [Nagi](references/nagi-09.json) | 183 cm · 7.7 头身，同款夜航制服，窄肩、尖下巴、细眉与圆眼 |
| [Mizuki](references/mizuki-09.json) | 168 cm · 7.25 头身，深蓝长发、月牙发饰与星轨裙 |
| [Akane](references/akane-09.json) | 175 cm · 7.65 头身，栗红短发、短外套与长裤 |
| [Claude](references/claude.json) | 长卷发、礼裙、花饰 |
| [Ren](references/ren.json) | 碎短发、护目镜、飞行夹克、长裤 |
| [Sora](references/sora.json) | 双丸子头、水手领、百褶裙 |

正常比例用 `style: anime`，五种发型和五套服装可以交叉组合。Kaito 和 Nagi 身高、头身、制服款式与配色相同，肩宽、腿长、发缝、发量和衣物松量各有区别。分别生成两张卡，比较 face、profile 和 front 图，以及 proportions.json 中的 traits。复用 identity、sculpt、physique、mark、construction 和 relief 可保留体貌与造型设置。有正面站姿原画时，可用[离线标定页](assets/landmarks.html)标记 13 个位置，调用 calibrate.py 输出拟合卡和逐点误差。具体数值范围和示例见[设计说明](references/anime.md)。

```sh
python -X utf8 scripts/atelier.py create --task ../task.json references/kaito-09.json --out ../kaito --size 900 --samples 8
python -X utf8 scripts/atelier.py create --task ../task.json references/nagi-09.json --out ../nagi --size 900 --samples 8
python -X utf8 scripts/atelier.py create --task ../task.json references/mizuki-09.json --out ../mizuki --size 900 --samples 12 --diagnostics
python -X utf8 scripts/atelier.py create --task ../task.json references/akane-09.json --out ../akane --size 900 --samples 12
```

[琥珀](references/kohaku-13.json) 的设计卡带有 `portrait`，输出 31 张白模图。新增的鬓角和五官近景用来核对发饰、眼线错层与鼻唇轮廓。正面检查眼片相对脸部的距离、月牙固定和刘海遮挡。动作中仍要复看侧脸和链坠。

其他带有 `relief` 的正常头身设计卡，打开 `review.html` 可看 29 张白模图。用正面与衣下基础层检查肩胯轮廓，再看肩背、手部、独立外套、穿着近景、下装、后脑和抬臂。0.8 卡只带 `construction` 时保留 19 张，更早的卡和 Q 版保留 11 张。也可以同时切换多个角色的角度，用「拖动对比」叠看两版的轮廓和实测尺寸差值。proportions.json 记录身高、含发高度、肩距、髋高、臂长等实测值。

```sh
python -X utf8 scripts/gallery.py ../kaito ../nagi ../akane ../mizuki --out ../compare.html
python -X utf8 scripts/quality.py status ../kaito
```

上面的 Mizuki 示例会同时生成 `viewer.html`。直接打开即可离线旋转、缩放和逐帧播放。用「基础层」「外套裁片」「下装」「发束」分开检查形体，点「手部」「肘部」「袖口」跟随动作，点「发梢」看发束末端。选择「人体高雕」，通过滑块在同等细分的光滑底面与原始雕刻之间切换。需要支持 WebGL 2 的浏览器，设备不支持时打开 `review.html` 逐张看图。

按[验收说明](references/acceptance.md)记录实际选择和证据。基础白模、形体精修、拓扑分件齐全后用 develop 产生上色候选，再核对 UV 与材质、骨骼与物理、最终呈现。缺图、双眼眨眼不同步、退回、漏项或输入文件改变时会阻止进入上色。手改形体后可用 `clay` 复查，启色时沿用验收过的实际比例。新结构提供连续的贴身基础层和独立外衣，头和靴子独立。旧 anime 卡可在副本中加 `"relief": {}` 启用 0.9，原有参数优先。重建无法保留手工编辑。头脸专项高雕、独立脚趾、专用贴图、口型与物理需按目标另做。

### 通过白模验收后再上色

```sh
python -X utf8 scripts/atelier.py develop ../ruri --out ../ruri-paint --surface plum --size 1024 --samples 16
```

带 `silhouette` 的新卡默认按服装选择梅花印纹或素色织物。带 `construction` 的旧卡可以显式选择 `plum` 或 `satin`。已有手工展开时选 `palette`。查看衣饰、发梢、中性光和棋盘图，检查每件展开和内嵌 PNG。分件之间允许复用贴图空间，GLB 保留基础材质，完整分色节点保存在 Blender。详见[上色流程](references/finish.md)。

### 选对文件

| 文件 | 用途 |
| --- | --- |
| `character.blend` | 可编辑母版。选择 SM_Body，视口一级，雕刻和渲染三级。控制网格 8,611 点，11 个面组 |
| `character.glb` | 诊断用完整人物与动作，贴身层为一级 34,190 点。检查 52 骨、30 根指骨权重、49 帧与眨眼 |
| `sculpt.glb` | 三级静态贴身层 547,010 点。形态键 Smooth 取 0 显示雕刻，取 1 显示无位移的同拓扑参照 |
| `viewer.html` | 内嵌两份模型。直接打开，切换肩胸、肩背、膝腿、指甲和掌心，按需载入高雕数据 |

两份 GLB 和转台由带渲染的 `create --diagnostics` 生成。母版保留可编辑的多分辨率数据。静态对照仅用于看形体，动作层用于检查绑定。

### 白模的四项复查

- **身体**　用 `definition` 调局部起伏。对照正面与肩背、指根和屈膝姿态，观察关节和轮廓。
- **掌指**　用 `relief.hands` 与 `relief.nails` 调掌弓、关节、指腹和甲缘。对比掌心、指甲和半握手近景，留意虎口、拇指对掌和关节挤压。
- **衣装**　用 `ease`、`folds` 和 `flare` 调整松量、褶皱和裙幅。`sleeve_fit` 和 `crease` 再调袖山余量与肘袖斜褶。前后片、内襟、袖口和下装可独立编辑。每侧袖窿检查 38 对外沿点，超过 0.1 毫米会阻止确认。
- **头发**　用 `volume`、`flow` 和 `part` 调整发量、走势和分缝。`layering` 与 `taper` 控制主次层和收尖。斜侧看发根和刘海，背面看发尾与衣领。

`clay.json` 记录静置、挥手、屈膝转头和半握手的两级抽查。检查流程在独立进程重新打开母版，对照同一控制网格的无位移曲面，核对各面组是否存在实际雕刻。`create --diagnostics` 另查 49 帧和中性 GLB 往返。发束间叠放、脸、靴子和细小装饰仍要逐项看图。结构检查和往返通过不会自动替用户确认造型。需要在三级下复查挥手过程，可按[三级逐帧复查](references/sculpt.md#可选的三级逐帧复查)运行 `scripts/sculpt_motion.py`。它会另存 49 帧的穿插和回位报告。

## 检查表情与换装

完成六项复核的高雕分件版可以追加好奇、微笑、专注三组表情。保留原来的眨眼和挥手。马尾、鬓发或裙边随动作摆动，发髻与长裤保持固定。形态键可编辑，跟随已烘入动画。打开 `viewer.html` 可在同一帧比较分色、GLB 原色与白模，隐藏外套查看肩、肘与衣下打底。

```sh
python -X utf8 scripts/atelier.py perform ../ruri-paint --out ../ruri-motion
python -X utf8 scripts/atelier.py jacket ../ruri-motion/character.blend --state off --out ../ruri-inner
python -X utf8 scripts/atelier.py jacket ../ruri-inner/character.blend --state on --out ../ruri-restored
python -X utf8 scripts/atelier.py finish ../ruri-motion/character.blend --target SM_Sleeve.L --roughness 0.19 --proof --out ../ruri-sleeve
python -X utf8 scripts/atelier.py undo-finish ../ruri-sleeve/candidate.blend --change ../ruri-sleeve --proof --out ../ruri-undo
```

`perform` 读取已通过复核的目录。其他命令读取文件。外套切换靠集合显隐，关闭版 GLB 不含外套，恢复时需保留 .blend。局改和撤回按单个槽生成新副本。对照[动作与外套](references/finish.md)、[单槽局改](references/edits.md)和[网格穿插](references/gaze.md#已有工程的网格穿插)各自的适用范围。

## 沿用 Q 版设计卡

新建的 Q 版眼片贴合脸部曲面，眼白、虹膜、高光与睫毛可分件编辑。白模中记录双眼 10 个开合时点，确认半闭时眼片仍在脸前。配色后另外查看面部、半闭和斜侧近景。旧工程保持原结构，升级程序不会改写已有角色。

```sh
python -X utf8 scripts/atelier.py create --task ../task.json references/ren.json --out ../pilot --size 780 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/sora.json --out ../sailor --size 780 --samples 12
```

复制任一 Q 版设计卡，独立修改 `hair`、`outfit`、`pin`、`head_scale`、`leg_scale` 和 `width_scale`。将礼裙换成其他衣服时去掉 `back` 或设成 `plain`。脚本同步调整头部形态键、骨骼和相机构图。先看多角度白模再决定是否继续调整。

## 制作一位 Q 版礼裙角色

复制 [示例设计卡](references/claude.json)，调整发型、眼睛、表情、发饰、后腰蝴蝶结和配色。也可以添加自己的本地参考图、采色点和观察记录。角色由参数和建模脚本生成，原画的结构仍需人工解读。[设计卡字段](references/chibi.md#通用字段与参考图)与[验收方法](references/acceptance.md)

```sh
python -X utf8 scripts/atelier.py create --task ../task.json references/claude.json --out ../dress-01 --size 800 --samples 12
python -X utf8 scripts/quality.py status ../dress-01
```

打开 `character.blend`，第 19 帧看眨眼，第 23 帧看挥手，第 49 帧看回位。第二条查看当前验收进度。前三项通过后运行下面的命令。独立复查适用于换过导出设置后核对文件。每次运行请使用新的输出目录。


```sh
python -X utf8 scripts/atelier.py develop ../dress-01 --out ../dress-color
python -X utf8 scripts/atelier.py rig-check ../dress-color/character.blend ../dress-color/character.glb --out ../audit-01
```

## 在原角色上加新装

从上面的分件版继续，在新目录试做夜蓝罩裙。想看杏橙色时，从同一份分件版另跑一次，改用 `--palette apricot` 和新目录。

```sh
python -X utf8 scripts/atelier.py wardrobe ../dress-color/character.blend --palette midnight --out ../night-01
python -X utf8 scripts/atelier.py finish ../night-01/character.blend --target SM_AT_Cuff.L --roughness 0.78 --out ../cuff-01
python -X utf8 scripts/atelier.py compact ../night-01/character.blend --out ../grouped-01
```

在 Blender 大纲视图切换 `10   ATELIER` 查看罩裙和袖口，切换 `11   ATELIER` 查看头发和靴饰。两组都关掉就能看原装。视口和渲染需分别切换。第二、三条命令各自从夜蓝分件版起步。若要带着袖口改动合并，第三条改为读取已选的 `../cuff-01/candidate.blend`。

## 返修旧角色

Mio 的左右袖口、腰带和内搭共用材质。这个示例展示了如何只减弱左袖反光，并且保留右袖、原动作和表情。

<p align="center"><img src="docs/wave.png" width="370" alt="Mio 戴黄色贝雷帽、穿青绿色雨衣，抬起左手"></p>

| 修改前 · 粗糙度 0.12 | 修改后 · 粗糙度 0.72 |
| :---: | :---: |
| ![左袖口有明显亮斑](docs/detail_before.png) | ![同机位下高光变柔和](docs/detail_after.png) |

## 试用

使用仓库当前代码，或[下载 main 分支源码](https://github.com/Sulley-naer/character-atelier/archive/refs/heads/main.zip)。解压后将包含 `SKILL.md` 的 `character-atelier-main` 文件夹改名为 `character-atelier`。先在这个目录执行 `python -B -X utf8 scripts/atelier.py --version`，核对版本与本文一致。GitHub Releases 中的旧包不一定对应当前源码。

将整个目录放入 Codex 技能目录，保留 `scripts`、`references`、`agents`、`assets` 和 `docs`。升级前将原安装移到技能目录之外单独保留。已有模型工程无需迁移。也可在源码目录直接使用命令行。

**升级注意**　1.8.1 新写入的审阅记录须逐项填入 `pass:实际观察`。用户确认或代选另附与候选文件匹配的授权记录。发现待测项要停下。[审阅格式与旧记录](references/acceptance.md#六个阶段的证据) · [限制局改范围](references/edits.md#盘点与局改)

可以这样请 Codex 帮忙

> 请用 $character-atelier 检查我提供的 Blender 工程。只减弱角色本人左袖口的反光，保留颜色、右袖、腰带、脸和原动作。先确认范围，在新副本中试改。

### 本地复现

使用 Python 3.10+ 标准库、Blender 及其 glTF 导入导出功能。此前示例在 Windows 和 Blender 5.3.1 上验证。1.8.1 在 Linux 和 Blender 4.3.2 上实测了部分路径。1.8.4 在 Windows 和 Blender 5.3.1 上复测了新建白模与诊断流程。1.9.0 在同环境实测两种头身的三渲二试渲、手办方向及白模重开复查。命令行工具无需外部服务账号。使用 AI 客户端时，请另行确认其数据处理方式。

将 Blender 加入 PATH，或将环境变量 `BLENDER_EXE` 指向可执行文件。也可以在子命令前传入 `--blender "完整路径"`。以下命令在技能目录运行。

```sh
python -X utf8 scripts/brief.py T25 T26
python -X utf8 scripts/atelier.py demo --out ../mio-demo --size 768 --samples 16
python -X utf8 scripts/atelier.py inspect ../mio-demo/V1.blend --out ../mio-scan
python -X utf8 scripts/atelier.py finish ../mio-demo/V1.blend --target SM_Cuff.L --slot 0 --roughness 0.72 --out ../mio-edit
```

每次运行都要使用新的输出目录。快速检查数据时给 `demo`、`create` 或 `wardrobe` 加 `--no-render`。要看材质对照请保留渲染。

打开 `V2.blend` 后按空格播放。第 19 帧眨眼，第 25 帧抬手。切换名称以 `06 COAT` 开头的集合可以在视口中显示或隐藏雨衣。按 F12 查看灯光下的效果。

## 交付可继续编辑的角色

完成六项复核后，对选定的上色目录运行以下命令。带表情、换装或材质调整的副本要单独审阅。具体见[交付与复验](references/delivery.md#10-的副本选择与可迁移交付)。

```sh
python -X utf8 scripts/atelier.py deliver ../ruri-paint --out "../handoff/Ruri 01"
python -X utf8 scripts/atelier.py verify "../handoff/Ruri 01" --source ../ruri-paint --reopen
```

打开 `index.html` 对照白模和上色图，进入 `viewer.html` 转动及播放。继续编辑时从 `character.blend` 另存，恢复白模用 `recovery/clay.blend`。保存原审阅工作区，交付包可以独立移动。清单指纹单独留存，移动后用 `--expected` 比对。

## 当前能力

| 命令 | 结果 |
| --- | --- |
| `brief.py` | 检索 158 条制作规则与 64 个设计用例，支持创建任务草稿 |
| `create` | 从新旧设计卡生成可编辑白模、重建卡、审阅页与检查报告，可选中性 GLB 诊断 |
| `clay` | 在独立进程对已有可信工程出无贴图多视角和几何报告 |
| `viewer.py` | 从完成诊断的白模或通过技术检查的上色变体生成内嵌 GLB 的离线转台 |
| `gallery.py` | 同步比较同一角色的不同版本或多个角色的共同视角 |
| `quality.py` | 查询进度，按阶段保存带版本及证据摘要的复核记录，单独选定后续副本 |
| `deliver` | 核对已选来源，另址重开白模、上色恢复点和最终模型，再制作可迁移交付包 |
| `verify` | 离线校验交付包，可选核对原审阅记录、外部留存指纹和重新运行 Blender |
| `collection.py` | 校验多份交付包，生成同步切换白模、上色和定稿视图的角色图鉴 |
| `develop` | 由已复核的白模副本产生上色候选、6 至 14 张彩图和 GLB，实测本机往返 |
| `sculta` | [本地安装与检测、硬质配件试做、按三视图计划装入副本并重开检查](references/sculta.md) |
| `wardrobe` | 从兼容的分件工程加装罩裙和配饰，检查旧对象、可见状态、旧骨架与导出文件 |
| `replay` | 对照三份工程，单独复用一次粗糙度调整，目标已变时停止 |
| `compact` | 保留带形态键的网格，按集合和材质合并兼容部件，输出来源映射和检查报告 |
| `rig-check` | 复核单骨架单片段的静置与逐帧矩阵、顶点权重、形态键和动作范围 |
| `inspect` | 读取当前场景的对象、骨架、形态键、动作、材质及外部依赖清单 |
| `perform` | 在六项已复核的高雕上色版追加表情和跟随，逐帧检查动作与穿插 |
| `jacket` | 在高雕上色分件版开关独立外套，导出可见部件 |
| `undo-finish` | 单独撤回一次独立材质覆盖，保留其他改动 |
| `finish` | 在指定网格对象的材质槽上独立修改粗糙度，另存并重开检查 |
| `demo` | 从零生成固定的原创样例、三版可编辑工程、GLB 和检查报告，包含未改与误改两组反例 |

### 开发与复测

对两份不同的已交付模型运行 `python -B -X utf8 tools/check-delivery.py ../package-a ../package-b --source ../a-motion`，在临时副本中检查文件错配、过时预览、异常恢复点及未确认的副本。需要同版 Skill、原始审阅记录和可用临时空间。

仓库已带浏览器运行文件。常规 Blender 流程与查看转台均无需 Node.js 或联网。可选的 Sculta WASM 命令行需要本地 Node.js 18 以上版本。[配置好 Sculta](references/sculta.md) 后可用 `python -B -X utf8 tools/check-sculta.py` 复测配件补回、绑定和同名纠偏。开发时运行 `python -B -X utf8 -m unittest discover -s scripts`。装好 Blender 后运行 `python -B -X utf8 tools/check-construction.py ../test-nine --relief`，逐一生成九种发型与服装组合，核对两个层级的四种姿势，并确认跳过渲染时无法通过白模验收。去掉 `--relief` 检查 0.8 的三种姿势。

开发回归时，可以在仓库根目录运行 `python -B -X utf8 scripts/blender_slot.py tools/check-performance.py -- ../mizuki ../akane --out ../contacts.json`。该脚本临时对高雕白模施加形态键，一级检查峰值与动作关键帧，加 `--full` 检查全部 49 帧。三级固定抽查四帧。只输出报告，不修改白模或生成启色工程。

在仓库根目录运行 `python -B -X utf8 scripts/blender_slot.py tools/check-sculpt.py -- ../mizuki` 可重开上述带诊断的工程，核对高雕和光滑参照的顶点、三角面和法线，再在内存中模拟清空位移、改错层级、袖窿错位及穿插。不会保存测试修改。

仅在更新浏览器依赖时重建运行文件。在独立目录安装 three 0.180.0 和 esbuild 0.25.9 后执行 `node tools/build-viewer.cjs ../viewer-deps/node_modules`，最后一个参数指向该目录中的 node_modules。生成的 `assets/three-atelier.min.js` 含 Three.js、OrbitControls、GLTFLoader 和 MIT 许可，随转台内嵌。

### 使用边界

- `compact` 可用于本工具的分件模板，`wardrobe` 罩裙仅支持礼裙。附件使用模板坐标，身体改形后要人工检查穿插。已启色的分件工程合并时会应用普通细分，保留独立的多分辨率基础层。文件可能更大。保留原分件工程用于局改。
- `finish` 对所选对象中使用指定槽的所有面生效。支持本地直连的 Principled BSDF 与本工具的 satin、plum 标准节点结构，粗糙度须为固定值。先确认选区，使用可信工程副本。
- `demo` 示范特定角色的衣物显隐、骨架跟随和局部返修。任意原画建模、任意人物自动换装和游戏控制仍需单独制作与验证。
- `rig-check` 在 Blender 中重新导入，检查每个整数帧和静置蒙皮。正常头身模板还核对变形后的网格位置与指骨权重，使用输出目录中的临时文件逐帧比较。报告只覆盖本地模型文件，不判断游戏引擎兼容性。
- 64 个用例用于设计与评估，不能据此推断有 64 项自动化测试通过。对外分享结果前请检查日志、工程内嵌路径和打包的参考图。
- `create` 的 Q 版分支使用 Q 版人形模板与预设部件，支持三套服装和四种发型。当前头发随头部运动，手指不能独立摆姿，服装未做物理模拟。使用 `python -X utf8 -m unittest discover -s scripts -v` 可检查设计卡、旧件保护、合并映射、局改冲突和骨架对比逻辑，无需启动 Blender。

[技能入口](SKILL.md) · [运行与验收细节](references/run.md) · [规则库](references/rules.json)
