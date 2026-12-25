# 日系角色的比例、标定和身份

高质量定制要先核对输入素材、使用许可、母版结构和审美基准。新版正常头身模板包含从颈根到指尖和脚踝的连续贴身基础层，头和靴子独立。0.9 支持在三级多分辨率上继续雕刻贴身基础层。开放口腔、独立眼球、脚趾、特定人物的精细解剖、通用换装、生产级拓扑、定制图集和布料物理需按项目另外制作。超出范围时明确欠缺，按实际需求单独制作和复验。别把模板生成、检查数量或多边形数量当作美术完成度。

## 正常头身的日系角色

从 [Kaito](kaito-09.json)、[Nagi](nagi-09.json)、[Mizuki](mizuki-09.json) 或 [Akane](akane-09.json) 复制新卡。省略 style 的旧卡仍走 Q 版。两类卡共用 name、request、inferred、palette 和 references，格式见[共用字段与参考图说明](chibi.md#通用字段与参考图)。模板间不能直接互换骨架和手工编辑。

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/kaito-09.json --out ../review/kaito --size 900 --samples 8
python -X utf8 scripts/atelier.py create --task ../task.json references/nagi-09.json --out ../review/nagi --size 900 --samples 8
python -X utf8 scripts/atelier.py create --task ../task.json references/mizuki-09.json --out ../review/moon --size 900 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/akane-09.json --out ../review/map --size 900 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json ../review/moon/rebuild.json --out ../review/moon2 --no-render
```

| 字段 | 默认值与范围 |
| --- | --- |
| `style` | 必须写 `"anime"` 才启用正常头身 |
| `height_cm` | 168，范围 150 至 195。鞋底至头顶，不含头发 |
| `heads` | 7.25，范围 6.8 至 8。按下巴至颅顶的长度计算，调整躯干与腿长并同步静置骨架 |
| `width_scale`、`eye_scale` | 均默认 1，范围分别为 0.93 至 1.10 和 0.90 至 1.06 |
| `hair`、`outfit` | 长发 long、短发 bob、偏分碎短发 swept、马尾 pony、发髻 chignon，星轨裙 orbit、长裤 trousers、邮差夹克与长裤 courier、交领长裙 haori、交领长裤 gi，分别默认 long 和 orbit |
| `pin`、`expression` | 月牙饰在人物本人左 left、右 right 或禁用 none，微笑 smile 或安静 quiet。默认 left 和 smile |
| `earrings`、`blush` | 耳坠 drop、耳钉 stud 或无 none，腮红线 lines 或无 none。默认 drop 和 lines |
| `identity` | 可选对象，未填字段使用原版比例。仅限 anime |

新建人物时，先阅读原画，辨认人物本人左右、发型、服装、配色和动作。正常比例的日系人物可复制 [Mizuki 星轨裙](mizuki-09.json) 或 [Akane 长裤](akane-09.json)，保留 style 为 anime。按 height_cm 和 heads 调整身高与头身，身体宽度和眼睛分别用 width_scale 和 eye_scale 调整。保留 construction 和 relief，用 create 生成后核对 proportions.json、29 张白模图、52 骨和手指。仅有 construction 时沿用 0.8 的 19 张，均无时保留 11 张。不要用新卡覆盖手改版。检查下颌、侧脸、发饰、肩肘、手腕、着地和挥手时的穿插。交付时说明 Blender 分色与 GLB 基础材质的区别。

### 0.10 的造型与正面比例标定

[Ruri](ruri-10.json) 身高 164 cm，7.08 头身。她的马尾偏向本人左侧，交领配宽袖，后裙摆长于前片。[Itsuki](itsuki-10.json) 身高 187 cm，7.84 头身。平眉、宽肩、簪发髻，穿交领上衣和长裤。发型和衣装可以独立搭配。使用 pony、chignon、haori、gi 任一项或加入 `"silhouette": {}` 会同时补全未指定的 relief、construction、sculpt 和 physique。原有值优先。

| silhouette 参数 | 范围 | 适用部位 |
| --- | --- | --- |
| tie_height、fan | −1 至 1、0.78 至 1.25 | 束发点高低与束发蓬度 |
| swing、tail_length | −0.84 至 0.84、0.72 至 1.25 | 马尾偏移与长度，偏移正值朝角色左边 |
| fringe | −1 至 1 | 刘海方向与收尾 |
| bow | 0.72 至 1.12 | 交领后腰结宽度 |
| sleeve | 0.76 至 1.25 | 袖管松量，交领款另有灯笼袖余量 |
| train | 0.72 至 1.23 | 裙摆长度与前后落差 |

含负数的项默认 0，其他项默认 1。发饰和发束、前襟与腰封可能有设计叠放。除了静置，还要看侧面、屈膝、挥手与转头时的后裙、袖口和发梢。默认参数 25 组可在仓库根目录用 `python -X utf8 tools/check-construction.py ../all-cuts --silhouette` 复查。这组几何检查不含渲染，不能直接放行启色。

**有清楚的正面图时**，可用 [离线标定页](../assets/landmarks.html) 打开本机 PNG 或 JPEG，在正面站姿图上标 13 个点。L 是人物本人左侧，在画面右边。头顶测颅顶，脚底取地面中点，两侧肩、髋、膝、踝与腕点关节中心。不要把发冠、肩甲和衣物外缘当作关节。保存 front-marks.json。也可由制作者按同一格式填写标记。坐标从图像左上角开始，x 向右，y 向下，单位为原图像素。

```sh
python -X utf8 scripts/calibrate.py references/ruri-10.json ../front.png ../front-marks.json --out ../fit
python -X utf8 scripts/atelier.py create --task ../task.json ../fit/fitted.json --out ../clay --diagnostics
```

程序核对参考图摘要、点位与左右顺序，依据正交站姿反推头身、肩宽、肩斜、髋高、骨盆宽、站距和臂长。保留卡中身高、整体宽度、其他体型和原有取色设置。标记图仅作测量，若需要在工程内保留参考图，另在设计卡 references 中声明。fit-report.json 列出目标、回投影与逐点误差。膝高和踝高用于检验，不能独立拟合。最大点误差超过全身高的 1.2% 时标记 check_pose。越界默认停止，明确添加 --allow-clamp 后才输出边界候选和 clamped 记录。请对照正面、斜面和侧面复核。透视、动作、遮挡及背面信息仍需人工判断。单张正面图没有绝对身高或景深信息。

正面站姿参考图可用 [标定页](../assets/landmarks.html) 和 scripts/calibrate.py 拟合骨架比例，按运行说明对照逐点误差。颅顶不计发量，左右以人物本人为准，透视和衣物遮挡处只作估计。新卡可参考 [Ruri 马尾交领长裙](ruri-10.json) 和 [Itsuki 发髻交领长裤](itsuki-10.json)，用 silhouette 调整束发、腰结、袖形和裙摆。独立检查侧脸、后脑、肩袖、后裙与膝盖。

### 面部与身体参数

参考 [Kaito](kaito-07.json)、[Nagi](nagi-07.json) 和 [Akane](akane-07.json)。两组参数只用于 anime。未启用 construction 时，省略整组保留原构造，写空对象选择新构造和默认值。正数区间默认 1，跨零区间默认 0。相对位移按一个头长计算。mark 需有 sculpt，取 none、freckles、left 或 right，左右依角色本人。

| 所在组 | 字段与范围 | 部位与检查 |
| --- | --- | --- |
| sculpt | cheeks 0.89～1.09，jaw_angle 与 chin_depth −1～1 | 颧颊宽度、下颌角和下巴前后，查看斜侧面 |
| sculpt | eye_level ±0.032，iris 0.74～1.10，lid_curve −1～1 | 眼位、虹膜与睑缘弧度。核对半闭眼和闭眼 |
| sculpt | bridge 0.55～1.50，lip_height ±0.021，smirk ±0.018，brow_lift ±0.022 | 鼻梁、唇位、嘴角高差和双眉高差 |
| physique | inseam 0.93～1.07，pelvis 0.90～1.15，ribcage 0.90～1.16，shoulder_drop −0.09～0.14 | 髋高、骨盆、胸廓、肩斜度 |
| physique | reach 0.93～1.08，hands 0.90～1.15，upper_arm 0.88～1.33，forearm 0.90～1.26 | 臂展、手掌、上臂与前臂轮廓 |
| physique | thigh 0.90～1.17，calf 0.86～1.21，stance 0.83～1.48 | 大腿、小腿和站距。检查裤筒与靴口 |

新版脸以连续截面、局部起伏和独立眼部层表现。眼白和虹膜随眼睑裁切，闭眼由形态键驱动。身体、衣装和骨骼共享静置坐标变换。新版长裤使用一张从腰口到两条裤腿的连续网格。traits 另列髋高、膝高、踝距、臂长与掌长。省略 construction 的旧版缺少完整衣下基础层，手指仍是独立部件。所有模板的面部线条和耳朵单独建模，没有生产级口腔、全脸表情系统、自动重拓扑、纹理展开和布料仿真。设计参数不保证任意极值组合都自然。

### 定制五官和体型

将下列字段放进设计卡的 identity 对象。眉眼斜度默认 0，其余为相对倍率，默认 1。Kaito 和 Nagi 展示两种不同的成年角色轮廓。男性造型可以从 Kaito 起步，再自由更换服装、发型、配饰和五官。

| 字段 | 范围 | 效果 |
| --- | --- | --- |
| jaw、chin | 0.90～1.30、0.80～1.45 | 下颌角宽度、下巴宽度与前凸 |
| nose、mouth_width | 0.70～1.45、0.85～1.32 | 鼻梁与鼻尖起伏、嘴宽 |
| eye_gap、eye_open | 0.93～1.07、0.60～1.08 | 双眼间距、眼睛开度 |
| eye_tilt、brow_angle | −0.016～0.018、−0.020～0.040 | 外眼角、眉尾上下倾斜，正值上扬。以头长为基准的偏移系数 |
| brow_weight | 0.75～2 | 眉毛粗细 |
| shoulders、waist、neck | 0.94～1.25、0.94～1.15、0.94～1.24 | 肩宽、腰围轮廓、颈部粗细，联动衣物和骨架 |

例如在一张 anime 卡上合入以下片段。eye_scale 仍控制眼睛整体大小，width_scale 仍控制全身宽度。

```json
{"identity":{"jaw":1.18,"eye_open":0.79,"brow_weight":1.4,"shoulders":1.16},"earrings":"none","blush":"none"}
```

在相同身高和头身下对照正面和侧面。proportions.json 的 traits 从静置数据读取双上臂骨起点间距、下巴往上 18.4% 头长处的脸宽、左眼白网格高度和嘴部线条宽度，单位为厘米。这些是模型截面和网格跨度。修改设计卡后重新生成，不会自动迁移手工改动。极值组合仍需检查刘海、眼睑、围巾与袖口。

这里不接受 back、leg_scale 或 head_scale。按[通用字段](chibi.md#通用字段与参考图)填写颜色与参考图。运行后检查以下内容。

- `proportions.json` 从重开的分件工程读取静置网格，包含身高、头长、头身、含发饰总高和鞋底位置。核对报告与设计卡。含发饰高度用于检查构图。
- develop 生成的 `character.blend` 的三段明暗和边缘色由节点生成。GLB 保留基础色与标准材质，环境光和显示软件会影响观感。纯分色的 palette 不支持 finish 或 replay，wardrobe 只支持 Q 版礼裙。compact 可在副本上使用。
- 52 根 FK 骨骼含左右各 15 根指骨，姿态模式下可逐节旋转。动作按 24 fps 制作，第 19 帧眨眼，第 23 帧挥手，第 49 帧回位。保留动作副本再改姿势。没有 IK、自动口型、发衣物理或任意姿态防穿插。
- develop 在常规六张图外增加 face、profile 和 bust。有 sculpt 时另出半闭眼。blink 在正常比例版为近景。检查下颌、眼睑闭合、发梢与肩膀、手指、袖口和脚底。仅 create 加 --diagnostics 时提前提供中性导出。[重建与参考图](chibi.md#通用字段与参考图)、[单独复查](clay.md#复查已有工程)与[文件保护](edits.md)也适用。

需要区分相似角色时，参考 [Kaito](kaito-09.json)、[Nagi](nagi-09.json) 和 [Akane](akane-09.json)。sculpt 控制面部，physique 控制躯干四肢与站距，mark 选择面部标记。先按人物特征调整 identity 的下颌、下巴、鼻梁、眉眼、嘴宽与肩腰颈。发型和服装可独立换。保留同一人物时沿用设计卡中的 identity、sculpt、physique、mark、construction、relief、头身和眼睛大小。需要比较时固定发色、服装、镜头和表情，查看 face、profile、front 与 proportions.json 中的 traits，复查眼睑闭合和肩膀抬起时的轮廓。
