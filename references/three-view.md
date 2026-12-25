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

### 第二步 先找差异，再决定是否改

第一遍只看原图与正侧背，分出确实可见的结构、视角差异、遮挡和推断。第二遍依据用途找证据，先排影响辨识度、轮廓、形变的问题。写出一条可复验的偏差、对应原图位置、拟修改范围与另外两面的保护要求。每次只实施一条，候选清单随新图重评。无问题就停止。下例仅演示输入格式，假设只有正面原画，另外两面仅核对原有结构。

```powershell
python -B -X utf8 scripts/threeview.py plan ../before --kind correct --part "衣领" --basis front --front "正面领口最低点比原图低一指宽" --side "缺图推断，侧面后领贴合颈部" --back "缺图推断，背面两侧领尖保持对称" --issue "正面领口误压到胸前结饰" --action "上移前领下缘并重测间距" --protect "保持侧颈间隙、背面领片和结饰不变" --out ../collar-plan.json
```

| 选项 | 约束 |
| --- | --- |
| `correct` | 按真实原图视角或已有明确需求 `brief` 纠偏，保留可核实的出处。若纠正擅加物件，按精确名称逐个传 `--remove-object`。不要批量改名或重排物件 |
| `restore` | 原图可见而模型缺失的部件，`--basis` 指向真实原图，`--visible` 写明原图位置。需创建独立物件时逐个列 `--allow-object`，不能用通配符或推断补饰品 |
| `technical` | 配合 `--basis technical`，把穿插帧、扭曲位置、超预算量等实测证据写入偏差。允许轮廓不变，复测相同指标并保存技术报告 |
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

按 `next_checks` 中的键逐项填写。启用该记录的六个阶段均需 `tri_front=pass:front|观察`、`tri_side=pass:side|观察`、`tri_back=pass:back|观察`。无相应原图时标记“推断”“无原图”或“缺图”。合图可见的角度写“合图可见”，其余标记推断。返修版 form 另交 `correction=pass:视图名|实测改善和保护范围`。每条都写本阶段的新观察，不能复用改前结论。发生退步、技术未测、原图冲突或缺失影响重要设计时保留待验或退回。新设计需求另记用户决定。没有通过，不得把当前稿用作成品。

原图缺面时写明哪些区域依据现有结构推断。改动后回到[白模复查](clay.md#复查已有工程)。每次只推进已获准的范围。
