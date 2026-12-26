# 阶段检查与放行

只处理本版 `quality.py status` 指出的阶段。应有的原图缺失时先找回来源，视图失效时回到[白模复查](clay.md)。用户只要求看图或试用时停在预览。

先看真实图，核对本版的 `art`、`next_checks` 和 `review_views`。有 `tri_front / tri_side / tri_back` 时逐面引用本版对应视图，返修白模另写 `correction`。不要复制其他阶段的观察。偏离目标时保留旧版并返修。用户只需反馈是否更接近想法，不能据此跳过专业检查。改变方向需另存任务并重验，局改沿用原有约束。

## 六个阶段的证据

有 `art` 的任务，六阶段与后续 `select` 选择都在原有检查之外加一条 `--check "art_路线=pass:视图名|本版画面观察"`，用 `next_checks` 中的真实键和本版 `review_views`。各阶段不能复用之前的画风观察。中间四阶段只能由制作者 `checked` 后推进。三渲二 form 的 `art_cel` 引用 `toon_front` 或 `toon_profile`，另加 `toon_shadow` 引用 `toon_face` 或 `toon_cheek`。例子仅说明输入格式，实际观察需另写。

```text
--check "art_cel=pass:toon_profile|侧脸下唇到下巴的外线连续，和发梢分开"
--check "toon_shadow=pass:toon_cheek|脸颊暗面止于鼻翼外侧，未切过远侧眼睛"
```


| 阶段 | 必须写的检查项 | 暂停或回退条件 |
| --- | --- | --- |
| form 基础白模 | silhouette 全身轮廓、portrait 脸与气质、movement 代表动作 | 比例、关键视角或身份不对。静态目标注明动作范围 |
| sculpt 形体精修 | anatomy 人体和面部过渡、layers 发束与服装层次及特征件 | 体块生硬、受力不明、靠花纹或灯光遮问题 |
| topology 拓扑与分件 | pieces 可编辑性及衣下结构、flow 关节布线和接缝 | 缺面、结构互穿、变形破坏轮廓 |
| surface UV 与材质 | uv 展开与烘焙范围、light 不同光照及颜色 | 拉伸、接缝、材质遮盖形体问题。纯色项目按实际范围记录 |
| rig 骨骼与物理 | binding 绑定动作与往返、dynamics 附件动态 | 漂移、穿插、表情丢失、目标要求的物理未测 |
| final 最终呈现 | match 对照目标与多角度、reopen 重开交付文件和限制 | 关键要求未证实或尚未选择最终外观 |

使用 `quality.py status 目录` 读取待审阶段和 next_checks。逐项观察实际结果。新记录用 `quality.py record 目录 阶段 --decision 决定 --basis "实际依据" --check "键=pass:具体观察"`，每个键单独传一次 `--check`。例如确实看过抬臂时的画面后，可以写 `--check "movement=pass:抬臂时腕口与手掌分离，放下后回到原位"`。静态项目写清所查静置姿势及约定范围。任一必需项失败、未测或缺图都应保持待审，或用 rejected 退回。禁止为跳过流程补写观察。

**新建白模的特别规则**

当 `required_decision` 为 `assessed`，form 由制作者看图并实测，传 `--decision assessed`，不传 `--authority`。上面的通用格式在此阶段扩展为每项 `--check "键=pass:视图名|实测结果"`。按 `next_checks` 逐项记录，视图名取自 `assessment.views`。每条说明具体部位和可见结果，至少六个有效字或字符，勿复制标准本身。只能在证据真实充分时写入。

| 项目 | 观察方法 |
| --- | --- |
| silhouette | 用 front、side、back 或 quarter 指明关键轮廓，兼看其余角度 |
| portrait | 用 face、cheek 或 profile 核对眉眼位置、下颌和发根 |
| movement | 游戏或动作目标引用 motion 或 bend 并检查动作全程。静态项目可引用静置图，写明适用范围 |
| focus_1、focus_2 等 | 逐一验证本任务的可见标准，例如确实观察后记录 `--check "focus_1=pass:back|两侧发髻分别高出头顶，中间保留明显弧线"` |
| tri_front、tri_side、tri_back 或原有 reference 项 | 逐面引用 front、side、back 并写同角度对照。整张设定图另选关键视图。写清可见差异与不可见处的推断 |

带透视记录的三渲二任务在 `rig` 阶段用 `art_cel` 引用本版动作或眨眼图（如 `wave` 或 `blink`），静置图不能证明动态遮挡。启色后按[三渲二分区验收](finish.md#三渲二分区验收)定位误差。

**固定透视**　仅在 `next_checks` 要求时，按实际返回的键逐张填写。下列句式说明观察方法，不能复制为项目结论。`screen_rest` 指透视静置，`screen_pose` 指保持相机不动后的动作，`toon_screen` 与最后一张透视白模同帧。每项必须引用自己对应的视图。原有正交、普通动作与 `toon_shadow` 检查照常保留。

```text
--check "screen_rest=pass:screen_rest|斜前方能看到远侧眼角，鬓发与领片之间留有空隙"
--check "screen_pose=pass:screen_pose|抬臂时掌缘仍在下巴外侧，袖口没有出框"
--check "toon_screen=pass:toon_screen|同帧的发梢和指尖描边分开，眼线可读"
```

`quality.py status` 返回的 `three_view.screen` 记录纵向视场角、观察方向、构图、静置帧与动作帧。检查失败保留待验或拒绝，不用更换镜头掩盖风险。所有相关 `layers.json` 必须覆盖这次的 `peak`。实测没有包含用户要的招式时，记录已测的诊断范围和缺失的实际动作，禁止用样例结案。

如 `needs_layers` 为真，create 会自动进行 49 帧中性 GLB 诊断。手改后复查时用 `clay --diagnostics`。另用 layercheck 选择与实际风险相关的部件对，测第 1 帧、动作峰值、危险区间的子帧和第 49 帧。以下仅示范检查 Sora 的右手掌与面部。实际还要覆盖手指、发梢等相关部位。

```powershell
python -B -X utf8 scripts/atelier.py layercheck ../sora-test/character.blend --mesh SM_Hand.R --against SM_Face --pairs-only --frames 1 16.5 19 21.5 23 24.5 28 49 --out ../sora-layers
```

在 form 记录中用 `--evidence ../sora-layers/layers.json` 附同一母版的报告，多份可重复传入。报告必须有受检部件对、起止帧和中间子帧，逐帧无命中。未测和无法求值不能算通过。若有命中，先辨明设计接合与意外穿插，返修后用原风险组合复验。脚本无法判断选中的组合是否覆盖实际风险。往返、相交检测及字段检查只能验证各自范围，仍需直接看图并实测目标动作及运行环境。不能用喜欢、要试用或代选授权替代任何检查。

**确认与代选**　写入 confirmed 或 delegated 时，另传 `--authority 路径`，指向本地独立 JSON 文件。先核实真实选择或明确授权，再由制作者据实整理。只记录必要出处和范围，避免存入整段对话。授权文件需随原审阅目录保留，变更后旧记录会失效。工具核对字段和文件指纹，无法鉴定发言人的身份或代替看图。

| 字段 | 填写方式 |
|---|---|
| stage | 与 record 的阶段一致。使用 select 时填 selection |
| decision | 与本次决定完全一致，取 confirmed 或 delegated |
| blend_sha256 | record 使用当前 status 的 source_sha256。select 使用候选版的 blend_sha256 |
| reference | 真实用户选择或授权的可追溯出处，例如项目决策记录编号 |
| scope | 用户允许选择的范围、版本及限制，不能从审美代选推导出付费或外传许可 |

checked 只记录技术实测。checked 与 rejected 均不传 --authority。附加截图或报告用可重复的 `--evidence 本地文件`。相对路径从执行命令的目录计算。旧记录沿用原格式读取，明显的未测、未授权占位仍会被拦截。旧目录追加新记录时遵守新规则。保留失效记录，在新目录按实复核。以下只演示退回分支。

```powershell
python -X utf8 scripts/quality.py record ../review/trial form --decision rejected --basis "侧脸下颌与原画不符，抬臂后袖口和手掌相交"
```

- confirmed 只用于确有用户明确选择的版本。delegated 只用于已有明确审美代选授权且实际看图之后，写清授权范围。final 以及缺少新建目标的旧工程 form 必须满足其中一项。新建 form 只接受制作者按标准复核。不得替用户填写虚构决定。checked 用于中间四项的实际专业复核，不需要每一步找用户确认。
- 通过前三项后，在新目录运行下方命令。工具直接读取经复核的白模文件，在副本中启用设计色板，生成彩图和 GLB 候选并实测。该步不会把待审的材质、物理或最终画面记为通过。后面三项在候选目录按序记录。技术测试不能替代审美确认。任一依赖过期都需要复核。只有六项齐全时 `delivery` 才会显示 `review_complete`。

```powershell
python -X utf8 scripts/atelier.py develop ../review/kaito09 --out ../review/kaito-color --size 900 --samples 12
python -X utf8 scripts/quality.py status ../review/kaito-color
```

正式上色时再查[材质与动作](finish.md)。交付完整工程时再查[选择、打包与复验](delivery.md)。
