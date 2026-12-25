# 预览、选择副本与交付

## 预览与交付范围

默认交付本地可编辑模型、所需交换文件与检查记录。若要求引擎可用，另按约定平台、动作和预算实测。没有目标环境就注明缺口，不能宣称实机可玩。

每次交付可预览的角色版本时，直接给出本地总览和离线 3D 页的可点击链接，标明角色、版本和审阅状态。总览沿用月珠样式。所有新生成的角色 3D 预览默认使用随包的离线工作台，顶部切换分色、白模和 GLB 原色，右侧选择部件和特写，底部控制动作时间轴。仅显示模型支持的功能。使用 scripts/viewer.py 生成，优先提供 viewer.html 直达链接。完整包用 index.html 和 viewer.html，阶段稿沿用 review.html 与可用的 viewer.html。不要为补预览伪造定稿或绕过验收。交付前离线打开，核对图片、模型、旋转、动作与返回链接。

使用最终文件另址重开，逐项记录实际产物、检查环境、结果、限制与恢复点。检查骨骼层级和姿势、蒙皮、动作、表情及关键材质，换装时核对开关前后。同一机位对比新旧外观。关键项失败则回退或修复复验。Blender 导出再导入只证明本机往返。技术检查与用户对外观的选择分别记录。

## 1.0 的副本选择与可迁移交付

仅在需要交付完整角色时使用。白模预览、指定局改、旧版换装和合并可停在相应范围。暂存目录、技术检查和图册都不会替人做审美决定。保留来源、允许修改的范围、测试环境和不能保证的部分。

### 选择待交付副本

六项已审的上色版能直接进入交付。后续的表情、外套与带 `--proof` 的粗糙度候选各有 `variant.json`。生成副本后查 `status`，按实际画面检查变化区域、受保护的对象和原动作。比较眼睛开合、表情、动作回位、左右袖、头发及衣摆。先沿来源顺序完成选择。一个副本只记录一次，退回后另建新目录。旧副本若缺少材料对照、动作检查、原版或外部佐证，先保留它，再从完好的来源做一次完整复测。

```powershell
python -X utf8 scripts/quality.py status ../ruri-motion
python -X utf8 scripts/quality.py select ../ruri-motion --decision delegated --basis "$授权依据" --authority "$授权文件" --check "match=pass:$画面观察" --check "protected=pass:$保留项与限制"
```

这条命令演示没有画风记录的旧母版。若 status 列出 `art_*`，同一次 select 还须追加相应画风观察。

例中的四个变量需填真实的授权依据、授权文件路径和检查结果。只有用户明确选中该版才可写 `confirmed`。受托代选写 `delegated`，没有选择就保留待审。退回时填写 `--decision rejected --basis "具体原因"`。新版会记录来源目录，旧版可以给 `--parent` 指明上一版审阅目录。复用或撤销时还要保留已选的局改目录，必要时用 `--change` 指明。仅复核原始可控属性，不能把整份过时工程写回现版。选择依据保存在 `selection.json`，再次查询用 `quality.py status`。先前生成的图册只反映生成时的选择。

### 打包、移动和复验

```powershell
python -X utf8 scripts/atelier.py deliver ../ruri-motion --out "../handoff/Ruri 01"
python -X utf8 scripts/atelier.py verify "../handoff/Ruri 01"
python -X utf8 scripts/atelier.py verify "../handoff/Ruri 01" --source ../ruri-motion --reopen --expected "$单独留存的清单指纹"
```

- 多份独立交付包可用 `python -X utf8 scripts/collection.py ../handoff/Kohaku ../handoff/Ruri --out ../handoff/index.html` 生成上一级角色图鉴。只链接通过校验的下级目录。可切换共同视角。移动时带上整套目录并保留相对位置。
- 交付时给出新目录，保留命令输出的 `manifest_sha256` 到交付包以外。支持六项已审的本工具上色版及上述接续副本。未通过验收、缺帧、来源错位、图像缺失或恢复版重开失败时不生成成品目录。命令在目的盘暂存、另址重开、检查通过后再改名。预留多份工程和逐帧网格缓存空间。
- 整个文件夹可以一起移动。双击 `index.html` 看白模和上色图，在「并排对照」中独立选两张图。缩略图、方向键和全屏原图可用。点「旋转查看 3D」会打开内嵌实际 GLB 的 `viewer.html`，可看第 17.5 帧半闭眼、挥手与回位。WebGL 2 预览颜色和光照为近似效果。Q 版保留原来的 22 骨、眨眼与挥手。
- 改模型请另存 `character.blend`。回到白模用 `recovery/clay.blend`。若交付后续副本，还保留初次上色的 `recovery/paint.blend`。动画与 GLB 使用动作层，三级雕刻保留在 Blender 母版。设计卡移除了图片读取指令，供新建参考。手改、局改和动作要从工程继续。完整审阅工作区另留，方便后续复用中间版本、追溯变化。分享前留意工程内嵌素材、卡片和审阅文字中的私人内容与授权范围。
- 普通 `verify` 使用对应版本的 Skill 和 Python 即可。它比对清单与文件、恢复点、选择顺序、检查数值、GLB 形态通道、适用的材质记录与离线页面。新增、改写或缺失文件会失败，工作副本请放包外。加 `--expected` 可与外部留存的清单指纹核对。指纹不能证明审美意见的作者身份。
- `--source` 指向原审阅目录，可复核整条来源、所有前序决策及局改分支。`--reopen` 需 Blender，会重新打开恢复点与成品，用实际 GLB 检查骨架、权重、形态与 49 帧动作，正常头身还检查每帧形变和 30 根指骨权重。高雕卡逐点核对三级贴身层。可分别或组合使用这些选项。核对输出中的 `linked_source`、`reopened_now`、`expected_checked` 确认本次实测范围。已烘焙跟随只覆盖当前动作，未测其他软件、实时物理和对白口型。

`quality.py select` 为带图副本单独记录依据和保护项。先完成六项审阅，再按来源顺序复核追加的动作、外套和材质副本。未选择的副本不得当成已定稿。用 atelier.py deliver 在新目录重开、核对并打包。保留原审阅目录。交付 index.html、可编辑的 character.blend、GLB、恢复点和单独留存的清单指纹。移动后用 verify 复核，按需加 --source、--expected、--reopen。普通校验不启动 Blender。多份交付包需要共同审阅时，用 scripts/collection.py 在它们的上级目录生成可同步切换视角的角色图鉴。

## 合并部件并保留来源

```powershell
python -X utf8 scripts/atelier.py compact ../review/night/character.blend --out ../review/grouped
```

保留分件版供后续修改。输入应使用模板的可见、单材质、单集合、无对象动画的独立蒙皮网格和标准骨架修改器。允许匹配的细分设置。脚本在副本中应用细分，按集合与材质合并，形态键部件和新版双材质的 SM_Body 单独保留。`pieces.json` 将每个结果对象对应到原件列表。检查 `merge-report.json` 的数量、顶点、姿势与蒙皮，另查 GLB 的 `rig-report.json`。合并减少可操作的对象数，不承诺压缩、减面、提速或保留逐件编辑能力。合并后用相同相机和帧复看。

需要减少对象数量时，最后对通过造型验收且已启色的可编辑分件版运行 compact，独立保留分件版和 pieces.json。先检查合并前后的网格、姿态与权重，再看渲染。不要承诺体积、面数或帧率改善。

## 独立检查骨架与蒙皮

若问题是“动起来哪里不对”，先按[关节、接触与动画复核](rig-deformation.md)重现目标动作，分清姿势、权重、修形、外力和着色。下方命令核验交换文件。抓握是否贴合、释放后是否复原、玩家交互能否实时响应，须另留相应证据。

```powershell
python -X utf8 scripts/atelier.py rig-check "../review/lady01/character.blend" "../review/lady01/character.glb" --out "../review/audit01"
python -X utf8 -m unittest discover -s scripts -v
```

适用于单骨架、单个导入动作、整数帧边界、至多 600 帧的匹配工程。源工程使用当前时间轴，GLB 使用导入动作的实际范围。导入场景按 Blender 默认帧率读取，已用 24 fps 样例验证。其他帧率、重命名、合并网格或另做重定向时需另行核对。

1. 通过工坊的离线入口依次重开两个文件，检查骨骼层级、局部静置矩阵和每个整数帧的世界姿态、形态键数值。矩阵元素与形态键绝对误差上限为 0.0005。
2. 核对每个蒙皮网格对应的骨骼，检查每个原始顶点有 1 到 4 个正权重且总和接近 1。把骨架切到静置状态，在起始帧读取经过修改器计算的顶点。双向匹配世界坐标和对应骨骼的权重，位置容差为 0.00001 场景单位，权重容差为 0.0001。允许缝线处重复顶点。此项不比较面连接和逐帧的变形后表面。
3. 带 atelier_anime 标记的正常比例工程通过前两项后，额外核对逐帧变形和手指权重。每帧对同名网格比较世界坐标，序号对应失败时按双向最近点检查，距离容差 0.00001 米。30 根指骨各需至少一个权重大于 0.05 的顶点。查看 `surfaces.json` 的最大偏差、网格和帧号。检查不判断穿插和面连接。坐标逐帧写入输出目录的临时文件，约需每帧每顶点 24 字节。检查结束后自动关闭清理。正常头身角色在 create 的诊断模式和 develop 中要求该项通过。
4. 阅读 `rig-report.json` 的 status、errors、max_abs_delta 和 skin.mismatched_meshes。两个 SHA-256 用于确认复查的文件。详细数据在 rig-source.json 和 rig-import.json。失败时保留副本排查。缺报告、非零退出或 fail 均不能判为通过。

这项检查只覆盖 Blender 本机往返。交付范围为模型生成与文件检查，不要求安装或运行游戏引擎。

交付前用 rig-check 配对检查最终 .blend 和 .glb。develop、wardrobe 和 compact 已自动运行这一步。create 加 --diagnostics 只作白模技术往返。换过任何一个文件都要重测。正常头身另查 surfaces.json 的逐帧网格和手指权重，跳过时明确说明。留存 rig-report.json 和两个文件的哈希，说明实测的具体环境。
