# 启色、动作与外套副本

只在对应阶段通过后使用。已上色模型如只想改一个部位的反射，先读[局改范围与保护项](edits.md)，保留已完成部分。

## 分件展开与日本动画风格上色

先执行 `quality.py status`。只有前三项复核齐全，才在新目录开发材质。例如下方两份白模须已按[验收要求](acceptance.md)实际复核。

```powershell
python -X utf8 scripts/atelier.py develop ../review/ruri --surface plum --out ../review/ruri-paint --size 1024 --samples 16
python -X utf8 scripts/atelier.py develop ../review/itsuki --surface satin --out ../review/itsuki-paint --size 1024 --samples 16
```

- `auto` 对带 silhouette 的交领长裙用 plum，其他带 silhouette 的卡用 satin。更早的卡沿用 palette。satin 为素色织物，plum 增加梅花与流风印纹。两者要求 anime 和 construction。手改过 UV 或接缝时自动展开会停止，用 `--surface palette` 保留已有展开并另做材质。普通 Q 版用 palette。
- 每个蒙皮件单独占用 0 至 1 的坐标范围。衣片外层、内衬和边缘分开，人体和裤装分区投影。不同对象可重复使用同一张图，例如成组发束。检查 `paint.json` 中各件的三角形、拉伸比、覆盖率与接缝，重点看发尖、指缝和细边。面积过小、越界或正面积重叠会导致失败。数值检查不替代棋盘图和实际花纹检查。
- `textures` 保留 512 至 2048 像素的基础色 PNG，并打包进母版及交换文件。脸、虹膜、发束和袖片等使用贴图，其他件可只用色板。梳理过的三段光影与反射保留在 Blender。GLB 使用可交换的基础色、金属度与粗糙度。没有烘焙高雕法线，也不提供全角色共用的单一图集。梅花遮罩 `assets/wind-plum.png` 是为这套模板生成的原创黑白纹样，运行时只读取本地素材。
- 核对 `cloth` 袖口与裙摆、`fringe` 发根与发饰、`neutral` 中性光和 `checker` 棋盘。若上色暴露头皮、穿插或比例失衡，应退回白模。新版白模的 `construction.coverage` 沿中性头部的径向检查头顶和后脑，要求发壳外沿至少高于采样点 0.004 个头高，额前、鬓角和发束叠放仍需看图。
- `surface-audit.json` 记录母版重开、交换文件和内嵌贴图检查。保留各目录的相对位置，核对用户确认范围和实际动作后再写最后三项审阅。后续手改需要重新验证。

白模复核后按运行说明用 develop。plum 在服饰上印梅花，satin 保持素色，palette 适合旧卡或保留手改展开。检查脸和眼睛、耳侧头皮、发束、袖口、衣摆和棋盘图，确认换灯时依然可读。核对 paint.json、surface-audit.json，说明分件复用纹理和 Blender、GLB 的显示差异。

## 三渲二分区验收

先看有代表性的部位组合，按任务只查实际存在的部分。固定机位和曝光，分别转头、换主光、切到目标距离。一次只改一个变量，保存出错帧与同帧对照。把具体部位和结果写进 `art_cel`，同时保留实际材质与动作记录。

| 检查对象 | 如何定位问题 | 优先处理 |
| --- | --- | --- |
| 脸、眼睛、刘海 | 正脸到斜侧，眨眼再回位。对照关掉刘海、关掉线稿和完整效果时的眼神 | 先修真实穿插和发片轮廓。原画要求透出眉眼时只在对应区域控制混合，检查眼白漏出和侧脸穿透 |
| 发束和肩领 | 比较主发块朝向、发根暗面、亮带走向，低头与急停时逐帧看领口 | 高光碎裂先查法线、分区和遮罩。发尾静置正确但回弹碰肩时先调跟随、阻尼或关键帧 |
| 皮肤、布、皮革、硬件 | 同光下比较亮区宽度与边缘、暗部色相。远看是否还能分出结构 | 先分清材料，再调局部高光或粗糙度。不能用全身同一反光掩盖材质差别 |
| 描边与轮廓 | 特写、常用距离、最远可玩距离连续推拉，核对眼睑、发梢和接缝 | 白模正确而线条破碎时先查平滑方向、局部线宽和实际分辨率。缩小后已不可见的细节先不加面 |

只在需要时查[引擎适配](../docs/material-engine-handoff.md)。没有实际游戏画面时写清“Blender 预演，实机待验”。若目标是正式三渲二，单纯的分色预览不能据此通过。

## 表情、惯性跟随与独立外套

正常头身、三级人体高雕、启用 satin 或 plum 的分件母版可继续做这一步。仅使用可信本地文件。示例中的 `ruri-paint` 已经按六项复核过，保留原来的白模和审阅文件。先查 `quality.py status`。未做审美选择的角色保持待审，不能借用示例的结果。

```powershell
python -X utf8 scripts/quality.py status ../ruri-paint
python -X utf8 scripts/atelier.py perform ../ruri-paint --out ../ruri-motion --gain 1
python -X utf8 scripts/atelier.py jacket ../ruri-motion/character.blend --state off --out ../ruri-inner
python -X utf8 scripts/atelier.py jacket ../ruri-inner/character.blend --state on --out ../ruri-restored
python -X utf8 scripts/gallery.py ../ruri-motion ../ruri-inner ../ruri-restored --out ../outfit-review.html
```

- `perform` 在新副本上保留标准 24 fps、49 帧挥手和原眨眼。第 8 帧好奇，第 24 帧微笑，第 40 帧专注。脸颊、上下唇线、眉部等分件有各自形态键。马尾、散发、刘海尖和裙边按发型与下装选择可动件。头和手的原始运动驱动有阻尼的跟随曲线，烘入同一段动画。盘发的发髻与长裤不摆动。调整 `--gain` 可将跟随幅度缩放到 0.1 至 1。幅度不影响表情。新动作需另做跟随和穿插检查。
- `performance.json` 记录对象、权重和增益。`contacts.json` 记录各通道峰值、逐帧一级网格自交与部件相交、袖窿、三级贴身层自交及其与标记件的相交。发束相互遮挡、发饰、脸部贴合和靴子需要看图。发生相交须先查帧号和位置，有问题的形体退回白模。该功能不包含实时布料、头发物理、对话口型或完整面捕。
- `jacket` 对单独的 06 外套集合切换可见性。先确认 SM_Body 的深色贴身层完整且下装独立。关闭时母版保留隐藏件，GLB 仅导出可见件。用关闭版的 .blend 恢复整组外套，核对 `switch.json` 和重开结果。两版均保留头发、鞋、脸与下装。需要脱衣动作、游戏内切装或其他服装结构时另做设计。
- 两条命令默认附 `review.html` 和 `viewer.html`。转台离线显示 GLB 的基础色，默认近似 Blender 分色，点「GLB 原色」核对标准材质，点「看白模」临时隐藏色彩。可以在同一帧关闭外套再恢复。按钮仅改变观察状态。转台需要 WebGL 2，不支持时看渲染图。`--no-render` 只做技术测试。
- 用 `python -X utf8 scripts/quality.py status ../ruri-motion` 复验副本。已校验的操作、分件数及 GLB 报告以 `variant.json` 的文件记录为准。更改文件或重做造型后在新目录重新验证。变体的技术通过只针对当前文件，外观选择另记，不能用于替代白模验收。

已复核的高雕分件上色版可按需用 perform 追加表情、发梢和裙摆跟随。先看 49 帧双层检查，再看同机位脸部、眨眼、挥手、后发与回位。检查自然度和遮挡。跟随使用烘焙形态键，未做实时物理。独立外套用 jacket 切换副本的集合显隐，关闭和恢复都按当前可见件核对 GLB。变体用 quality.py status 再验，不继承原版审美选择。
