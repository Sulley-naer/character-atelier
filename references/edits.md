# 已有工程的局改、撤回和重放

- 局改用 T04、T26、T60。确认角色本人左右、表面与状态，查共用材质、贴图、镜像和实例。先分清固有色、亮纹、发光与反射。直接调粗糙度只适用于反射层面的候选。复杂材质或非独立面区需另做隔离和验证。保留同灯同机位全身与局部对照，复测转动与恢复。
- 续作用 J01、L01、L05。手改版、开工版、候选版分开，迟到结果不覆盖。作用范围按属性记录。未回复不算选中。失败保留原件和最近可用版本。

inspect 读工程。对用户项目的 finish 与 replay，先在任务记录填写 edit_scope，再传 --task 校验来源、对象、槽与数值。位置冲突须重新确认，禁止改名或丢掉约束重试。见[盘点与局改](#盘点与局改)。finish 只对明确的网格材质槽制作独立粗糙度候选。本工具 satin、plum 的固定粗糙度可用 --proof 做同灯局改对照和 GLB 复验。纯分色 palette 仍不适用。撤回单次独立覆盖用 undo-finish。只在用户已选定局改并确认来源时，用 replay 比较旧基准、旧候选与当前工程，将该值单独带到当前副本。冲突时保留各分支。demo 用 Mio 验证换装与返修。

## 盘点与局改

自然语言任务先在独立任务目录运行 `python -X utf8 scripts/brief.py --mode existing --request "原始请求" --new ../task-001.json`。参考[任务记录](intake.md#先选对任务)，只有范围不清楚才向用户澄清。核对原话、保护项、授权及目标面区，保留 request_id，把实际适用的规则编号写入 selected_rules。先用 inspect 核对目标槽，再记录本轮获准尝试的范围。

对用户工程使用 `finish` 或 `replay` 时，给下文的命令加 `--task ../task-001.json`。将任务里的 edit_scope 填为含以下五项的 JSON 对象。

| 字段 | 值 |
|---|---|
| operation | finish 或 replay |
| source_sha256 | 当前被修改的 .blend 文件 SHA-256 小写十六进制值。PowerShell 可用 `(Get-FileHash -Algorithm SHA256 文件路径).Hash.ToLowerInvariant()` |
| target | 核实后的对象全名，左右以角色本人为准 |
| slot | 非负整数，材质槽从 0 开始 |
| roughness | 本轮候选的固定粗糙度数值。replay 使用已选局改记录中的数值 |

命令与记录不符时停止，重核来源和授权。成功时 review.json 会记录请求编号和输入指纹。--task 只校验以上范围与规则编号，其他文字保护项仍须核对。原有不带参数的独立命令保留，适用于不依赖任务记录的测试。

replay 还会在各工程的起始帧核对目标变换。绑定部件相对骨架比较。没有骨架时，若目标发生位移，需要其余网格提供相同平移的证据。保留 placement-*.json。互换位置、转向、单个孤立物体位移或参考不一致时停止，回到目标高亮确认。这项检查不能判断同位置上更换的纹样或任意帧的变形。


```powershell
python -X utf8 scripts/atelier.py --blender "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" inspect "../examples/V1.blend" --out "../review/scan01"
python -X utf8 scripts/atelier.py --blender "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" finish "../examples/V1.blend" --target SM_Cuff.L --slot 0 --roughness 0.72 --out "../review/candidate01"
```

路径是示例。只在用户授权的可信副本上执行，关闭自动运行不等于系统级沙箱。轮到本次任务后才开独立离线后台进程，禁止手工把 worker.py 放到用户打开的 Blender 窗口。源文件不会另存到原路径。每个子进程限时 20 分钟，失败读 workers.log，保留失败目录排查。

inspect 读取当前场景，输出 inventory.json。核对对象、材质槽、共享用户、骨架、表情、动作、外部图和库。名字相同或镜像位置不确定时，先在另一视角核实。模型若是交换格式，需在隔离工程试导入并核对匹配关系后才考虑编辑。

finish 作用于指定对象使用该材质槽的所有面，索引从 0 开始。接受本地网格上的直连 Principled BSDF 或本工具的 satin、plum 标准节点结构，粗糙度需为未驱动的固定值。脚本保守拒绝关联库、未打包外图、部分实例或生成副本情况。调用前另查重复使用的局部、镜像、几何节点、实例、模拟与特殊驱动。此命令不画遮罩，不修改贴图，不按人类语义自动认左右，也不调光。初次执行时确认整个槽都在许可范围内。

它把单独材质绑定在对象槽，保留原网格和旧材质，另存 candidate.blend，随后另启进程读取 reopened.json。review.json 的 field_check 只比较记录的字段。个别动画、程序节点、外部资源、物理、灯光和像素差异不在通用检查范围。用户项目仍需基于同一镜头和帧进行视觉及功能复核，未通过时不要交付候选。放弃候选可直接回到原文件。若已有其他新改动，按槽恢复原材质到新副本再验，不能用旧文件覆盖新成果。

### 带图核对局部粗糙度

下面以已启色的 Ruri 副本为例。用户工程仍须有上节的任务授权与 `--task`。

```powershell
python -X utf8 scripts/atelier.py finish ../ruri-paint/character.blend --target SM_Sleeve.L --roughness 0.19 --proof --out ../ruri-sheen
python -X utf8 scripts/atelier.py replay ../ruri-motion/character.blend --base ../ruri-paint/character.blend --edit ../ruri-sheen/candidate.blend --target SM_Sleeve.L --proof --out ../ruri-mixed
python -X utf8 scripts/atelier.py undo-finish ../ruri-mixed/candidate.blend --change ../ruri-mixed --proof --out ../ruri-undone
```

`SM_Sleeve.L` 在正面图的右侧，指人物本人的左袖。粗糙度影响反射。要改花纹、色彩或发光需选择相应材质层。先看 `review.json` 和同一镜头的局部、转面、全身。只在选定局改后使用 `replay`。它仅携带已经核对的粗糙度，保留当前版其他对象和动作。`undo-finish` 读取指定局改文件夹中的候选和清单，在当前工程的新副本中恢复原始网格材质链接。要求原材质仍在、局改只被目标槽占用、该对象和材质没有后续冲突。已有对象级覆盖、连续多次覆盖或材质被其他部件复用时应另行审查。

`--proof` 用于可见的已上色三级分件版，另做贴图、UV、粗糙度、双文件动作往返和三组图。检查 `difference.json` 中的解码像素差异。像素有变化只能说明画面不同，实际反射范围和美术意图仍需核对。省略此参数沿用局部字段检查。保留 `candidate.blend`、`inventory.json`、`reopened.json`、`review.json` 和输入版本。

## 在手改版本上复用已选的局部调整

示例的 `night` 来自[礼裙附件](outfit.md#给已有礼裙添加两组独立附件)。用户工程仍须传 `--task`。

```powershell
python -X utf8 scripts/atelier.py finish ../review/night/character.blend --target SM_AT_Cuff.L --roughness 0.78 --out ../review/cuff
python -X utf8 scripts/atelier.py replay ../review/hand-edited.blend --base ../review/night/character.blend --edit ../review/cuff/candidate.blend --target SM_AT_Cuff.L --slot 0 --out ../review/combined
```

第二条需要另备从夜蓝版手改的 `hand-edited.blend`。先核实三者确属同一角色和任务。基准、当前、局改版由操作者明确指定。脚本比较三者记录的对象和材质字段，只允许从旧候选提取一次独立粗糙度变化。在当前工程副本中重新执行局改，重开后对照当前版。当前目标对象、材质或骨架的记录已变化时拒绝写出新候选，检查 `review.json` 中的 blocked 原因。其他输入错误查看日志。放弃合入可回到手改版，单看旧候选可回到 cuff 目录。该操作不判断美术意图，不合并网格、贴图或任意工程差异。

## Mio 换装和局改自测

```powershell
python -X utf8 scripts/atelier.py demo --out "../review/mio01" --size 768 --samples 16
```

加 --no-render 可快速回归数据，不能据此做视觉判断。自测固定创建从零建模的原创 Q 版雨林信使，依次保存 V0 内搭、V1 新衣、V2 袖口，并故意生成错误副本和撤回副本。wrong.blend 只作负例。不要交付该文件。report.json 在检查完成后生成。日志和本地任务说明里可能含本机路径，不外发。

- V0 到 V1 检查原有对象摘要与六个采样姿态。V1 到 V2 检查几何、权重、形态、骨架、动作曲线摘要、材质分配和粗糙度。故意给未改样例和直接修改共享材质的样例，必须各自判错。
- 以第 1、13、19、25、37、49 帧检查抬臂、眨眼、回位。随手臂移动的袖口与手的中心距离波动小于 0.003 个场景单位，左袖位移超过 0.45。限制仅供此三维样例回归。
- 重新打开 V2 后关闭再恢复外套集合。检查动作，渲染时还需对比 base 与 off、after 与 restored、detail_before 与 detail_after。PNG 内含元数据，检查实际像素。单独撤回材质后核对 V1 清单。
- 在临时内存中应用几何细分，再导出单段动画 GLB。另一进程重新导入，检查骨骼父子关系、四处粗糙度、左眼眨眼和袖口跟随。抽样网格的顶点均值允许 0.035 场景单位偏差，拆点会改变顶点均值。此项不能证明所有顶点、骨轴、材质视觉或所有动画帧完全一致。
- 验证软件仅为 Blender。GLB 用于检查带衣状态的交换结果，不包含 Blender 的集合开关、影棚和控制界面。样例没有完整手指、口型、解剖级关节、蹲跑动画、实时布料或游戏逻辑。角色源工程按 Blender 场景单位制作，未定实际身高。
