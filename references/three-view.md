# 按原图定位一项偏差

## 三视图优化

“再精细一点”需要先定位偏差。读任务里的 `refinement_rule`，从最近可用的静置白模目录打开 `three-view.html` 与原图。图中上下依次为正面、侧面和背面。首版对照最初参考与本版，迭代版并列最初参考、首版白模、改前和本版。点击图看细节。大动作另开动作图，按实际需求检查，禁止用一张好看的特写代替三视图。脚本可检查视角、证据及变更范围，不能自动识别所有造型偏差。

### 第一步 固定来源

- 首次新建按[任务记录](intake.md#新建前记录用途和标准)使用 `create --task`。设计卡中 `references.front/side/back` 各放真实来源，整张设定图用 `sheet`。用原始字节校验，禁止同一文件重复占用视角。原图随工程打包，复查时写入本地审阅目录。保持任务旁 `任务文件名.three-view.json` 与审阅目录可读，不删除记录来绕过计划。已有首版时 `brief.py --status` 的 `review_three_views` 表示先看对照页，不能重复发起首次新建。
- 老工程或外部 .blend 先在副本旁出基准。原图没打包时可重复传 `--ref front=路径`、`--ref side=路径`、`--ref back=路径` 或 `--ref sheet=路径`。不要把白模渲染作为原画。缺图只写已有来源，不强迫新手画齐三面。已有打包原图的任务沿用原图。
- 每次先用 `quality.py status` 读问题与待验项。单纯查阅用 `clay`。新版新建母版直接 `clay` 只供查看，不能作为新一轮首版。此前已生成的老审阅目录按老格式可读，发起优化前用当前版本重新出图以记录物件清单。

```powershell
python -B -X utf8 scripts/atelier.py clay ../original.blend --ref front=../front.png --size 320 --samples 4 --out ../before
python -B -X utf8 scripts/quality.py status ../before
```

### 第二步 逐版复盘并选择一项

#### 逐版复盘提示词

> 你是本版角色审阅人。每次开始优化、每出一个有效新版，都要自己打开真实预览，找出 **5～10 个有证据、可单独执行和复测的优化点**。先看图，再读记录。用普通话回答“最初想做成什么、现在做到哪、离目标还差什么、下一步先修哪里、如何证明修好了”。不要让用户逐条找错或替你验收。用户说喜欢只记录为感受。

1. **同机位找差异。** 在 `three-view.html` 里逐面对照原画、首版、改前和本版。首版只有原画与当前图。先看剪影、头身、肩髋、脸和发型，再看衣装分层、遮挡及关节。核对上一轮目标是否修好，有无退步，删掉已解决项，未解决项要有新证据。三面同一根因合并一条。不要把透视、光照、左右方向或姿势差当成结构错误。
2. **回到初始要求。** 对照用途、画风、质量标准、可见目标和局改边界，逐项写清证据。报告已达标 X/Y 项、具体剩余差距和缺证据项。验收阶段另看 `quality.py status`。目标数量不等于总工程完成百分比，不以面数、耗时或改了几版估算。
3. **看不出足够差距就换检查方法。** 回查[验收标准](acceptance.md)和相关指南。近景查[五官](face.md)、[眼神](gaze.md)、[发束](hairmesh.md)，三渲二查[明暗分界和描边](anime.md)，服装查[厚度与层次](outfit.md)，握物查[手](hands.md)和[姿势形变](rig-deformation.md)，材质查[实际呈现](finish.md)。按原需求放大边缘，比较目标观看距离、原有动作帧、临时着色、穿插或预算实测。优先复用已有证据，必要时离线串行补图。把指南用于发现偏差，不能把章节标题或未测猜想当成问题。
4. **按影响排序。** 先排阻碍用途、破坏辨识度、退步和穿插，再排影响轮廓、风格和近景品质的问题。后续阶段已有证据的差距可以列，明确标成后续。只有两条时继续自主对照目标、专项指南和补测，不能交两条就宣称复盘完成。证据仍不足五条则保留草稿和具体缺口，禁止编造、拆分凑数或开新修改计划。已满足全部要求时按原验收流程收尾，不为清单制造返工。

#### 记录与执行

```powershell
python -B -X utf8 scripts/threeview.py review ../before --draft --out ../v1-notes.json
```

由 Agent 填写草稿，勿改 `schema`、`source`、`last` 或已有目标。外部工程没有任务时按最初约定补 `purpose` 和 `goals.standard.target`，后续版会沿用这两项。它们和所选项的复测方法会进入工程记录，请避开私密信息。对每个目标填 `result`（`met` 已达标、`gap` 有差距、`unknown` 缺证据）和 `evidence`。`before.front/side/back` 写三条不同观察，缺面注明“缺图推断”，设定图注明“合图可见”或“推断”。`delta` 对照 `last` 写清上轮哪项改善、哪项仍有差距及是否影响保护范围，首版直接对照目标。各观察、证据、偏差、改法、保护项和复测方法至少六个有效字符。

`items` 按优先级填 5～10 项。下面只演示一条的字段，不能当作当前工程的发现。

```json
{
  "part":"衣领", "view":"front", "goal":"standard", "guide":"outfit",
  "stage":"form", "scope":"now", "kind":"correct", "basis":"front",
  "issue":"原图领尖止于结饰上方，本版盖住结饰上沿",
  "action":"只上移前领下缘至结饰上方",
  "protect":"保持侧颈间隙、背领与结饰位置",
  "check":"同机位正面可见完整结饰，侧背领缘与改前重合"
}
```

- 如草稿含 `screen_notes`，按已有字段分别写静置透视、动作透视和临时试渲的可见事实，至少六个有效字符。它们辅助判断原目标，不额外计入达标项。优先核对前版与本版相同视角，静置和动作之间只比运动与遮挡，不能把姿势差异算作形体进步。
- `view` 可定位到本版 `front/side/back`，也可用 `screen_notes` 中实际存在的视图名。点击问题卡片会显示该帧。`goal` 取本次草稿中有证据的 `gap` 键。`guide` 写查过的 `references` 文件名，去掉扩展名。`basis` 另指实际原画角度、`sheet`、`brief` 或 `technical`。
- `stage` 取 `form/sculpt/topology/surface/rig/final`。本阶段且授权内标 `now`，其余用 `later`。不能用后续计划提前改白模。必要时回到原有阶段验收，复盘不替代验收。

```powershell
python -B -X utf8 scripts/threeview.py review ../before --notes ../v1-notes.json --out ../v1-review
python -B -X utf8 scripts/threeview.py plan ../before --review ../v1-review/issues.json --pick 1 --out ../collar-plan.json
```

提交后打开 `issues.html` 复核清单和图片。只找任务时到这里结束，不执行 `plan`。获准实施时选优先级最高且可执行的一项，`--pick` 从 1 开始。保留复盘目录及相对路径。旧的未执行计划要重新复盘，已封存的审阅和交付不重写。新版本重新出清单，不能照搬旧结果。

| 选项 | 约束 |
| --- | --- |
| `correct` | 按真实原图视角或已有明确需求 `brief` 纠偏，保留可核实的出处。若纠正擅加物件，按精确名称逐个传 `--remove-object`。不要批量改名或重排物件 |
| `restore` | 原图可见而模型缺失的部件，`basis` 指向真实原图，`visible` 写明原图位置。需创建独立物件时逐个列 `--allow-object`，不能用通配符或推断补饰品 |
| `technical` | 配合 `basis=technical`，把穿插帧、扭曲位置、超预算量等实测证据写入偏差。允许轮廓不变，复测相同指标并保存技术报告 |
| `--field` | 仅按卡重建使用。逐一列实际发生变化的设计参数，如 `width_scale`、`identity.shoulders`。使用准确路径，不得趁机改其他参数。修改日志与可交付观察使用简要说明，不含本地私密信息 |

### 第三步 按原机位复测

手改时先复制原工程，以计划为限完成局改。以下命令只审查改好的副本，不能代替 Blender 中的实际修改。跨版本沿用相同 `--size`、`--samples`、集合和静置帧。首次测过动作时保留 `--diagnostics` 并重新检查风险部件。正交中心和比例沿用原版，超出画框先检查模型位移或尺寸。

```powershell
python -B -X utf8 scripts/atelier.py clay ../collar-copy.blend --plan ../collar-plan.json --size 320 --samples 4 --out ../after
python -B -X utf8 scripts/quality.py status ../after
```

若本轮只调模板可控参数，在该角色上一次 `create` 的审阅目录上做计划，并传 `--field`。复用同一任务、同一组最初参考，改卡副本，用 `python -B -X utf8 scripts/atelier.py create ../changed-card.json --task ../task.json --plan ../change-plan.json --size 320 --samples 4 --out ../revision`。不能用手改版重建模板，否则手工修改会丢失。独立角色使用各自的任务路径。

### 第四步 阻止走样

检查 `three-view.html` 和 `three-view.json`。对照原图、首版、改前及本版，检查改动是否只发生在计划部位。正侧背三张完全未变时不得宣称造型改善。技术修复另看实际测量。新增可见物件、消失或改名与计划不符时不能放行。物件清单只覆盖被审阅的可见几何体，同一网格中乱加的褶皱或饰品仍需看图核查。单纯重排拓扑有必要拆件时，先独立评估拆件需求，不能伪装成缺件补回。

按 `next_checks` 中的键逐项填写。启用该记录的六个阶段均需 `tri_front=pass:front|观察`、`tri_side=pass:side|观察`、`tri_back=pass:back|观察`。无相应原图时标记“推断”“无原图”或“缺图”。合图可见的角度写“合图可见”，其余标记推断。返修版 form 另交 `correction=pass:视图名|实测改善和保护范围`。透视问题引用原计划中的相应透视视图，并用三视图确认其他角度没有走样。每条都写本阶段的新观察，不能复用改前结论。发生退步、技术未测、原图冲突或缺失影响重要设计时保留待验或退回。新设计需求另记用户决定。没有通过，不得把当前稿用作成品。

原图缺面时写明哪些区域依据现有结构推断。改动后回到[白模复查](clay.md#复查已有工程)。每次只推进已获准的范围。
