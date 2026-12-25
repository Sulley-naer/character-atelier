# 本地执行与复核 · v1.11.1

用 `python -B -X utf8 scripts/atelier.py --version` 检查正在调用的版本。

使用 Python 3.10 以上标准库、Blender 和自带的 glTF 导入导出功能。此前示例使用 Windows 与 Blender 5.3.1，1.8.1 在 Linux 与 Blender 4.3.2 测试，1.8.4 在 Windows 与 Blender 5.3.1 复测白模路径。若 Cycles 明确报告缺少 OpenImageDenoise，CPU 渲染会关闭降噪并记录提示。检查噪点，必要时增加采样。示例使用 Cycles CPU，不需要外部账号。在技能文件夹中调用以下命令。优先传 --blender 指向可执行文件，也可设置进程环境变量 BLENDER_EXE，或从 PATH 查找 Blender。每个 --out 必须指向全新、可写、非技能目录的路径，避免覆盖。

独立刚性配件可选用 [Sculta 离线试做、补回和纠偏](sculta.md)。普通任务无需 Node.js 或 Sculta。配件入口使用同一份三视图计划和白模验收记录。

## 离线后台与多任务

默认走本机 Blender 的 `--background --offline-mode`，保留 `--factory-startup --disable-autoexec`。无需打开图形界面、连接 MCP、启动常驻服务或上传工程。离线选项控制 Blender 的联网偏好，不能隔离任意 Python 脚本或插件。只运行可信代码。

1. **先并行准备。** 读原图、白模、清单和离线转台，分头找差异、整理修改建议、写脚本。能靠现有证据回答的任务不启动 Blender。例如面部和发型两个任务先共看一组正侧背，再把兼容的修改汇总到一个副本。互斥的方案分别留稿，不得共写同一文件。
2. **需要场景时逐个运行。** `atelier.py` 的建模、检查、配件装配、头发、烘焙、渲染和重开共用一个名额。由一个负责人按既有计划合并同版出图，一次 `clay` 完成一组视角。不要按视角拆进程。等待时只保留 Python 调用，标准错误显示 `waiting for local Blender slot`。排队时间不计入工坊工作进程的 20 分钟限时。任务间释放进程，保留独立重开的校验价值。
3. **先看轻量结果，再按标准交付。** 只查结构时优先读清单，需要新数据时用 `inspect` 或支持 `--no-render` 的命令。跳过出图仍可能需要 Blender。几何、姿势、材质、镜头或目标规格变了，旧图只能作对照。预览不能代替规定的三视图、三渲二试渲、动作和交付检查。单个大场景仍可能超出内存，先排查场景占用，不自动降低验收标准。

临时编写、需要 `bpy` 的脚本和仓库内直接供 Blender 运行的检查脚本也要排队。以下入口接受 `--blender`（放在脚本路径前），或沿用 `BLENDER_EXE` 和 PATH。`--` 后原样交给脚本。

```powershell
python -B -X utf8 scripts/blender_slot.py ../my_check.py -- ../model-copy.blend
```

普通 Python 工具如 `atelier.py` 和 `tools/check-layercheck.py` 用系统 Python 直接运行，内部需要 Blender 时会排队。不要在 Blender 工作进程内再调用排队入口。工坊会拒绝嵌套启动，避免等待自己。

锁文件是用户主目录下的 `.cache/character-atelier/blender.lock`，多个工作区必须共用该目录。进程退出后系统释放占用，文件留在原处是正常现象。等待较久时检查前一任务的 `workers.log` 和进程状态。不要删锁、强关用户进程或改主目录插队。无法创建或取得锁时先处理权限和路径问题。旧版、不同用户、手动开的 Blender 和外部工具不受这把锁管理。

## 新建前记录用途和标准

先读已有任务和参考图。只查意图不会启动 Blender。下列前两条是不同输入，第一条演示信息不足，第二条演示沟通完成后如何记录。参数由制作者根据对话提取，脚本不自行推断用户已经同意。例子只用于复现流程，不要把示例答案用作默认值。

```powershell
python -B -X utf8 scripts/brief.py --mode new --request "做一个双丸子头的领航员"
python -B -X utf8 scripts/brief.py --mode new --request "做一个双丸子头的领航员" --purpose "第三人称游戏角色" --art cel --look "刘海大块分明，发髻外缘有细描线" --standard "背面也能认出双丸子头，挥手时能看清脸" --basis "本地回归示例，限测试" --criterion "背面两个发髻的外轮廓分开" --criterion "挥手时掌心不遮住眼睛" --new ../task.json
python -B -X utf8 scripts/brief.py --status ../task.json
python -B -X utf8 scripts/atelier.py create --task ../task.json references/sora.json --size 320 --samples 4 --diagnostics --out ../sora-test
python -B -X utf8 scripts/quality.py status ../sora-test
```

- `--mode new` 用于新建。`--mode existing` 用于已有工程的修改或诊断。未指定模式时只给关键词提示，含义不清先确认路线。`--status` 只读既有记录。新建先看 `intake.next_action`，读取已有记录时看顶层 `next_action`。
- `ask_user` 时把已知答案填好，合并问剩余的 `questions`，先等回答。`prepare_checks` 时由制作者整理用途、画风和效果的已定出处 `basis`、至少两项各自可观察的 `criteria`，不再向用户索要技术参数。`make_clay` 时才开始建模。任务中的私密原话和依据留在本地记录中。用途、画风、标准和观察项会写入工程和交付记录，请用可交付的简要描述。
- 有原图加 `--from-image`，把文件和观察写入设计卡 `references`。文件相对设计卡定位，图会打包进工程。正面只有一张就写一张，不用推断的背面冒充原图。`rebuild.json` 不带原图，按图重建要重新关联原图。旧角色请用 `clay` 复查手改副本，避免用旧卡重建。
- 每个角色使用独立任务，下文的 `../task.json` 替换成对应路径。`--example` 与 `--task` 互斥，只供内置卡预览或无渲染开发自测。示例即使有图也不能通过 form。旧工程不追填新建记录。
- 白模迭代时在任务 `clay_iterations` 逐版记录同机位图、偏差、改动和复测结果。`direction_feedback` 只记用户对该版是否有进步的原话及版本。撤回、改变用途、画风或质量目标后保留旧记录，按新目标另建任务并重测。预览不改变验收状态。

## 三视图优化

“再精细一点”需要先定位偏差。读任务里的 `refinement_rule`，从最近可用的静置白模目录打开 `three-view.html` 与原图。图中上下依次为正面、侧面和背面。首版对照最初参考与本版，迭代版并列最初参考、首版白模、改前和本版。点击图看细节。大动作另开动作图，按实际需求检查，禁止用一张好看的特写代替三视图。脚本可检查视角、证据及变更范围，不能自动识别所有造型偏差。

### 第一步　固定来源

- 首次新建按前面的 `create --task`。设计卡中 `references.front/side/back` 各放真实来源，整张设定图用 `sheet`。用原始字节校验，禁止同一文件重复占用视角。原图随工程打包，复查时写入本地审阅目录。保持任务旁 `任务文件名.three-view.json` 与审阅目录可读，不删除记录来绕过计划。已有首版时 `brief.py --status` 的 `review_three_views` 表示先看对照页，不能重复发起首次新建。
- 老工程或外部 .blend 先在副本旁出基准。原图没打包时可重复传 `--ref front=路径`、`--ref side=路径`、`--ref back=路径` 或 `--ref sheet=路径`。不要把白模渲染作为原画。缺图只写已有来源，不强迫新手画齐三面。已有打包原图的任务沿用原图。
- 每次先用 `quality.py status` 读问题与待验项。单纯查阅用 `clay`。新版新建母版直接 `clay` 只供查看，不能作为新一轮首版。此前已生成的老审阅目录按老格式可读，发起优化前用当前版本重新出图以记录物件清单。

```powershell
python -B -X utf8 scripts/atelier.py clay ../original.blend --ref front=../front.png --size 320 --samples 4 --out ../before
python -B -X utf8 scripts/quality.py status ../before
```

### 第二步　先找差异，再决定是否改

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

### 第三步　按原机位复测

手改时先复制原工程，以计划为限完成局改。以下命令只审查改好的副本，不能代替 Blender 中的实际修改。跨版本沿用相同 `--size`、`--samples`、集合和静置帧。首次测过动作时保留 `--diagnostics` 并重新检查风险部件。正交中心和比例沿用原版，超出画框先检查模型位移或尺寸。

```powershell
python -B -X utf8 scripts/atelier.py clay ../collar-copy.blend --plan ../collar-plan.json --size 320 --samples 4 --out ../after
python -B -X utf8 scripts/quality.py status ../after
```

若本轮只调模板可控参数，在该角色上一次 `create` 的审阅目录上做计划，并传 `--field`。复用同一任务、同一组最初参考，改卡副本，用 `python -B -X utf8 scripts/atelier.py create ../changed-card.json --task ../task.json --plan ../change-plan.json --size 320 --samples 4 --out ../revision`。不能用手改版重建模板，否则手工修改会丢失。下文每条独立角色示例都要替换为各自的任务路径。

### 第四步　阻止走样

检查 `three-view.html` 和 `three-view.json`。对照原图、首版、改前及本版，检查改动是否只发生在计划部位。正侧背三张完全未变时不得宣称造型改善。技术修复另看实际测量。新增可见物件、消失或改名与计划不符时不能放行。物件清单只覆盖被审阅的可见几何体，同一网格中乱加的褶皱或饰品仍需看图核查。单纯重排拓扑有必要拆件时，先独立评估拆件需求，不能伪装成缺件补回。

按 `next_checks` 中的键逐项填写。启用该记录的六个阶段均需 `tri_front=pass:front|观察`、`tri_side=pass:side|观察`、`tri_back=pass:back|观察`。无相应原图时标记“推断”“无原图”或“缺图”。合图可见的角度写“合图可见”，其余标记推断。返修版 form 另交 `correction=pass:视图名|实测改善和保护范围`。每条都写本阶段的新观察，不能复用改前结论。发生退步、技术未测、原图冲突或缺失影响重要设计时保留待验或退回。新设计需求另记用户决定。没有通过，不得把当前稿用作成品。

### 画风记录与同机位试渲

`--art` 填 `cel` 三渲二、`soft` 柔光插画、`figure` 手办质感或 `custom` 其他明确效果。`--look` 由制作者从已定风格提取可见特征，至少六个有效字符。`model_goal.art` 记录 `route` 和 `target`。不把头身、制作精度、已有卡片或“日系”当作光照风格。旧任务用于发起一次新建时需补齐画风，既有母版保留原审阅方式。已有模型只改一个部位时按原风格和保护范围核对，不要求重做新建问答。

| 新建阶段 | 画风复核举例，以实际的 `next_checks` 为准 |
| --- | --- |
| form | 三渲二比较中性图与分区阴影，柔光看转折，手办看厚度，自定义按指定图核对 |
| sculpt | 修正造成脸部脏影的小起伏，或保持约定的手办倒角与发梢间隙 |
| topology | 检查接缝、法线、变形后的亮带或外轮廓 |
| surface | 检查各部位颜色与反光、线宽或渐变。缺正式材质时不冒充终版 |
| rig | 看实际动作和回位，排查转头跳影、穿线、光泽突变 |
| final | 在约定镜头及目标环境复查，按需附构建、帧序列和性能记录 |

选择 `cel` 的 `create` 和重开母版的 `clay` 会用同一帧、角度、目标点和正交比例多渲染四张图。`front/face/cheek/profile` 与同名的 `toon_` 前缀视图配对。用 `python -B -X utf8 scripts/gallery.py ../sora-test --out ../sora-test/compare.html` 生成审阅页，点“同角度看明暗与描边”检查差异。保留白模版和试渲版，观察两版都存在的偏差。先排查采样、法线或光向造成的假象，再决定是否改形。缺图、无渲染或缺 Freestyle 支持时不能放行三渲二白模。

试渲在独立 Blender 进程临时覆盖材质，按法线与固定方向的夹角分两档亮度，Freestyle 画边线，至少 16 采样。它没有角色分区、真实投影或引擎描边。`develop` 的内置配色也不提供终版三渲二。实际约定含终版或引擎时按[材质与引擎交接](../docs/material-engine-handoff.md)继续，缺效果或目标环境证据就保持待验。

## 1.8 的视线、掌弓与衣褶

新建正常头身角色时，按需开启 `gaze_form`、`palm_form` 和仅裙装可用的 `drape_form`。已有可信工程可独立运行 `layercheck`，按真实对象名检查自交和多层穿插，支持整数帧范围和指定子帧。见[示例、可调范围和复核方法](gaze.md)。对照修正前后时保留同一组采样时刻，不覆盖原件。

## 可编辑发束与动作复查

新做日系薄面头发、二改现有发型或检查发束穿袖时，先读[发型制作与返修](hairmesh.md)。手工发片先检查侧面轮廓、法线和眼周遮挡，按实际物件用 [layercheck](gaze.md#已有工程的网格穿插) 辅查。以下两个命令适用于 HairMesh 工作流。`hairmesh` 单独写导线、网格副本、四视图和复核记录，`haircheck` 在不加载插件的独立进程逐帧检查指定对象。两个命令均复用本页的 Blender 路径与新目录规则。原版 create、clay 和已交付角色保持原流程。

## 白模先行与分阶段验收

本版延续分阶段验收。旧卡继续可用，`create` 现在默认保存白模工程和检查视图。原有的彩图与导出流程移到 `develop`。预设的骨架、基础动作、服装及色板数据用于早期验证，精修前只显示统一灰色。原画仍可按旧卡打包。生成网格与真实的雕刻、布线、材质制作各自验收。

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/kaito-09.json --out ../review/kaito09 --size 900 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/nagi-09.json --out ../review/nagi09 --diagnostics
python -X utf8 scripts/gallery.py ../review/kaito09 ../review/nagi09 --out ../review/compare.html
python -X utf8 scripts/quality.py status ../review/kaito09
```

- 打开 `review.html`。比较同名的不同版本时，gallery.py 可按输入顺序重复给出 `--label "人物 0.8" --label "人物 0.9"`。正面、45°、侧面、背面、正脸、斜侧脸、侧脸、半闭眼、闭眼、抬臂、屈膝转头共 11 张通用图，启用 construction 后另有 8 张，启用 relief 后再增加 10 张。模型朝向 −Y，Z 向上。正交相机按包围盒构图，宽体或长附件会影响画面比例。数值比例请查 proportions.json。典型动作在第 23 帧，半闭眼取第 17.5 帧，闭眼取第 19 帧。半闭和全闭时分别检查双眼各层的 Blink 数值。眼白、眼球、虹膜、瞳孔、睫毛和眼尾都要在场，缺失、禁用或数值不同步时，status 的 blockers 会指出对应对象。屈膝转头由临时 FK 姿势生成，供检查肩、肘、髋、膝及衣物，未写入母版。动作图仍需逐项看穿插。
- 多人或多版审阅页可选择「拖动对比」。左右各选一个角色，拖动画面或滑块看差异。数值只比较双方都已测量的静置尺寸，按右图减左图计算。白模页比较正交投影的角度、画面中心、取景范围与帧号。沿正交镜头方向的平移不影响对齐，取景或帧号不同会显示提醒。按 Esc 回到并排模式。
- `--no-render` 可仅生成模型与网格清单。缺图不能批准。加 `--diagnostics` 可提前导出中性材质 GLB，在 Blender 中检查骨架、蒙皮与动作，正常头身再核对逐帧变形。只作技术诊断，默认不导出。无需测试其他引擎。
- `clay.json` 记录机位、帧号、图片对比度、可见网格、UV 层数量和几何检查。空网格、无效坐标、孤立点线、非正常多面共边、相邻面绕序冲突、零面积面、模板权重或关节衔接错误均需处理。头脸主网格和连体裤要求闭合。发片、眼层、裙片等的敞边另列，需逐件判断。没有 UV 的纯色资产仍应明确说明范围。无自动审美评分、完整自交检查或任意动作防穿插保证。
- `quality.json` 保存该版本的证据摘要。每项通过前填实际观察与依据。前一项退回、证据缺失、检查失败或文件已改时停止。保留原件和失败记录，在新目录另做一版。手改用 `clay` 复查，不要照旧卡重建。下颌宽度按下巴上方 18.4% 头高处与网格边的交点测量。启用色板前后以这份白模的实测尺寸核对，允许经审阅的造型与初版设计卡不同。相同文件的已记录选择无需重复询问。改过形体时重新出图，原反馈用于对照，不能直接当作新版确认。
- `report.json` 与 HTML 是生成当时的快照。最新进度读取 `quality.py status`。正式审查记录保存在同目录，按顺序新增，不会覆盖。涉及前后两个目录或外部附件时保留相对位置。摘要用于发现版本漂移，不验证签字人的身份或文字内容。只使用可信的本地工程与记录。

### 离线旋转和分件观察

带 `construction` 的正常头身卡运行 `create` 时加 `--diagnostics`，并保留渲染，完成 GLB 往返后自动创建 `viewer.html`。上面的 Nagi 示例可以直接试用。生成时保留技能根目录的 `assets` 文件夹。查看时直接双击页面，无需服务器、联网或安装 Node.js。使用支持 WebGL 2 的浏览器，其他设备可打开 `review.html` 看静帧。

1. 拖动旋转、滚轮或双指缩放。点击「基础层」对比肩线与髋膝，再分别切到「外套裁片」「下装」「发束」。外套裁片只显示主裁片、内襟、袖子和袖口，细饰请看「完整」。
2. 「手部」镜头跟随右手。拖动滑块或选择第 19、23、49 帧查看眨眼、举手与回位。屈膝转头为独立压力测试，只见于审阅图。按「复位」回到完整白模。
3. 0.9 使用「人体高雕」加载静态三级贴身层。选肩胸、肩背、膝腿、指甲、掌心或全身，拖动滑块比较 0% 光滑底面至 100% 完整位移。滑块只影响网页。切到完整人物后，用肘部、袖口跟随动作，或点发梢查看独立发束。高雕数据按需解压，需支持 DecompressionStream 的现代浏览器。设备内存不足时可直接看静帧或打开 Blender。
4. 转台内嵌诊断 GLB 和本地运行文件。外部链接使用相对路径，移动时保留审阅目录。页面不会写入批准记录。若需另存页面，执行 `python -X utf8 scripts/viewer.py ../review/nagi09 --out ../review/nagi-turn.html`。现有文件、证据变化、无诊断或无渲染时拒绝生成。

### 六个阶段的证据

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

### 分件展开与日本动画风格上色

先执行 `quality.py status`。只有前三项复核齐全，才在新目录开发材质。例如下方两份白模须已按上节实际复核。

```powershell
python -X utf8 scripts/atelier.py develop ../review/ruri --surface plum --out ../review/ruri-paint --size 1024 --samples 16
python -X utf8 scripts/atelier.py develop ../review/itsuki --surface satin --out ../review/itsuki-paint --size 1024 --samples 16
```

- `auto` 对带 silhouette 的交领长裙用 plum，其他带 silhouette 的卡用 satin。更早的卡沿用 palette。satin 为素色织物，plum 增加梅花与流风印纹。两者要求 anime 和 construction。手改过 UV 或接缝时自动展开会停止，用 `--surface palette` 保留已有展开并另做材质。普通 Q 版用 palette。
- 每个蒙皮件单独占用 0 至 1 的坐标范围。衣片外层、内衬和边缘分开，人体和裤装分区投影。不同对象可重复使用同一张图，例如成组发束。检查 `paint.json` 中各件的三角形、拉伸比、覆盖率与接缝，重点看发尖、指缝和细边。面积过小、越界或正面积重叠会导致失败。数值检查不替代棋盘图和实际花纹检查。
- `textures` 保留 512 至 2048 像素的基础色 PNG，并打包进母版及交换文件。脸、虹膜、发束和袖片等使用贴图，其他件可只用色板。梳理过的三段光影与反射保留在 Blender。GLB 使用可交换的基础色、金属度与粗糙度。没有烘焙高雕法线，也不提供全角色共用的单一图集。梅花遮罩 `assets/wind-plum.png` 是为这套模板生成的原创黑白纹样，运行时只读取本地素材。
- 核对 `cloth` 袖口与裙摆、`fringe` 发根与发饰、`neutral` 中性光和 `checker` 棋盘。若上色暴露头皮、穿插或比例失衡，应退回白模。新版白模的 `construction.coverage` 沿中性头部的径向检查头顶和后脑，要求发壳外沿至少高于采样点 0.004 个头高，额前、鬓角和发束叠放仍需看图。
- `surface-audit.json` 记录母版重开、交换文件和内嵌贴图检查。保留各目录的相对位置，核对用户确认范围和实际动作后再写最后三项审阅。后续手改需要重新验证。

### 复查已有工程

```powershell
python -X utf8 scripts/atelier.py clay ../review/edited.blend --out ../review/clay02 --size 900 --samples 12
python -X utf8 scripts/atelier.py clay ../review/other.blend --out ../review/clay03 --collection "Character" --face-object "Head" --rest-frame 1 --motion-frame 24
```

独立进程禁用自动运行。在内存中换中性灯光和材质，保留原件。优先使用打包完整、没有外链的可信副本。普通工程手工指定面部网格、动作帧和角色集合，避免舞台或其他人物影响构图。常规工程未指定面部时按上方区域估算特写，未指定动作时只出静态图。透明贴片会按实体显示，实例、体积、隐藏件、未打包的外部资源和依赖脚本的变形需要单独核对。普通文件只支持白模审阅。只有 0.7 至 0.11 生成、保留原始色板标记和完整模板结构的白模才支持自动启色。局部集合预览不能代表整个角色。已配色的旧版分件工程可沿用原有局改、换装和合并命令。

## 正常头身的日系角色

从 [Kaito](kaito-09.json)、[Nagi](nagi-09.json)、[Mizuki](mizuki-09.json) 或 [Akane](akane-09.json) 复制新卡。省略 style 的旧卡仍走 Q 版。两类卡共用 name、request、inferred、palette 和 references，格式见下方 Q 版字段表与参考图说明。模板间不能直接互换骨架和手工编辑。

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

### 1.7 的鞋靴与足趾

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

### 1.6 的裙摆与屈膝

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

### 1.5 的袖型与弯肘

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

### 1.4 的双手与握姿

从 [琥珀](kohaku-140.json) 或 [树](itsuki-140.json) 开始。已有角色先保留母版。新建正常头身人物时，添加 `"hand_form": {}` 启用带掌垫、对掌拇指和连续甲床的双手。会自动补齐 relief、construction、physique 和 sculpt。发型和眨眼模式独立。旧卡不更改，Q 版不用这组参数。

| 字段 | 范围 | 观察位置 |
| --- | --- | --- |
| length | 0.94 至 1.08 | 四指长度，拇指末节随之微调 |
| fan | 0.78 至 1.17 | 放松时食指与小指张开程度 |
| cup | 0.75 至 1.22 | 两侧掌垫和掌心弧度 |
| opposition | 0.79 至 1.17 | 拇指朝掌心的方向和距离 |
| nail_bed | 0.84 至 1.11 | 甲床沿指尖的长度 |

以上默认值均为 1。整手大小由 physique.hands 控制。掌纹与甲床起伏另用 relief.hands 和 relief.nails 微调。手部皮肤从腕部连续接入前臂，指甲通过三级多分辨率雕刻生成，一级 GLB 只保留近似形状。拇指和四指使用不同的骨节位置和截面。左右手共 30 根指骨，手指首端和中间关节使用渐变权重。

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-140.json --out ../review/kohaku140 --diagnostics --size 640 --samples 9
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-140.json --out ../review/itsuki140 --diagnostics --size 640 --samples 9
python -X utf8 scripts/gallery.py ../review/kohaku140 ../review/itsuki140 --out ../review/hands.html
```

白模增加 thenar、knuckles、left_palm、grip_side 和 grip_left。配合 palm、nails、grip 看左右手与关节。琥珀带分层短发，共 51 张。树为发髻，共 47 张。上色后复核 hand_back 和 hand_palm。掌心处于背光时，分段卡通着色会削弱浅掌纹，判断掌垫与甲缘的实际起伏时对照白模和多分辨率雕刻层。

`clay.json` 的 hand_form 中，sides 按 L、R 列出掌垫、拇指方向和五指数据。nail_mm 是三级甲床中央相对同一控制网格的光滑极限面的局部高差。其他长度以当前头长乘 physique.hands 作单位。poses 中的 cap 为指尖超出末节骨端的距离，pulp 为末节截面厚度，travel 为指尖相对张开的位移。contacts 检查张开、过渡和半握的一级与三级自相交。检查复制骨架与身体，不改母版动作。交付时重开白模、最终模型和存在的上色恢复点，复比上述测量。

手动改拓扑、替换骨架或改变原点后需要重新标定截面。张开和半握是诊断姿势，未写入 49 帧挥手动作。握武器、攥拳和交叉手指须按道具和动作单独检查。指甲未提供独立换色或贴片。

### 1.3 的分层短发

从 [琥珀](kohaku-130.json) 或 [茜](akane-130.json) 复制设计卡到新任务。只在正常比例 `"style": "anime"` 和 `"hair": "bob"` 下使用。添加 `"bob_layers": {}` 会补足 portrait、silhouette、relief 和 construction。眼睑遮挡按 blink_mode 单独选择。旧卡、手改模型和其他发型保持原样。

| 字段 | 范围 | 可见变化 |
| --- | --- | --- |
| graduation | 0.68 至 1.34 | 后颈内外层发尾高低差，数值大时层次更明显 |
| sweep | −1 至 1 | 后发的左右偏梳方向，默认 0 |
| separation | 0.72 至 1.24 | 外层离开主发束的幅度 |
| temple | 0.80 至 1.18 | 耳前主束与鬓角过渡的宽度 |

除 sweep 外默认值为 1。保留 construction 中的发量、分缝和流向，配合 portrait.bob_turn 调整内扣。围巾装会一同抬高下段转折。头顶、刘海和翘发独立保留。两侧合计 14 束主发、8 束覆盖层、6 束细发、4 束过渡和 2 束贴脸主发。独立分件允许自然交叠。

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-130.json --out ../review/kohaku-130-white --diagnostics --size 640 --samples 8
python -X utf8 scripts/quality.py status ../review/kohaku-130-white
```

1. 两张样例卡各有 46 张白模。先看 bob_core 的头顶和 14 束主发，再看 bob_fall、bob_left、bob_right。对照 nape 和 tips，检查上层是否突然截断、尖端是否排成锯齿、鬓角是否遮住耳坠。上色后再看除独立内层以外的三张近景。
2. 复核 `clay.json` 的 `bob_layers.locks`。发根中心应在头顶网格内，前半段要穿出表面。逐束核对独立网格、原始环数、头骨权重、截面收束和相邻切向变化。距离按头长归一化。主束落点左右各自应有高低差。拓扑重建、改名或拆分会使原始模板检查失效，保留旧版并在新母版中重新建立检查。
3. 用 --diagnostics 核对挥手全程发束与服装。上色后用 perform 测试发梢跟随。交付时重开白模、可选的上色恢复点和最终版本，比对未变形的短发。动作版额外核对 60 条 GLB 发束曲线和 49 帧头部局部空间中的位移。`bob_mm` 对每束依次记录发根前三圈和末圈相对首帧的最大偏移，单位为毫米。发根和末帧回位的容差是 0.005 毫米。发束之间、链坠和耳饰的遮挡仍需看图。发梢使用烘焙动作，没有实时碰撞解算。
4. 源码仓库中的 tools/check-bob.py 可测试 34 组发束。tools/check-bob-faults.py 用可丢弃的副本验证发根悬空、漏绑和网格折返等故障。两项都用 `scripts/blender_slot.py` 排队运行，在 -- 后传新的输出 JSON 路径，故障测试再附白模所在目录。

### 1.2 的眼睑遮挡

正常头身新角色可从 [琥珀](kohaku-120.json) 和 [树](itsuki-120.json) 开始，或在 anime 卡中增加 `"blink_mode": "occlusion"`。这会补足 face_form 等缺省项。已有的头脸参数会保留。沿用手改母版时请先另存，单独重做眼部和动作，避免重建时丢失修改。没有此选项的旧卡沿用原有眨眼方案。

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-120.json --out ../review/kohaku-120-white --diagnostics --size 640 --samples 12
python -X utf8 scripts/quality.py status ../review/kohaku-120-white
```

1. 在 42 张白模视图中按 lid_open、lid_early、lid_half、lid_late、lid_shut、lid_reopen 的顺序看眼部。用 lid_angle 和 lid_seal 从另一侧检查内外眼角与睫毛。上色后再对照这八张近景。下眼皮出现硬圈、眼角有黑点或眼线旁漏光都需要退回检查。
2. 眼白随开口收窄，虹膜、瞳孔和五块高光由上下眼睑的真实表面遮住。眼片仅在深度方向轻微退让。原有 Blink、SlideEarly、SlideLate 三条曲线需要配套使用。直接拖动单条 Blink 不能重现完整的滑动。美术调整后检查两侧 32 个眼部网格和闭眼接缝。
3. `clay.json` 的 `blink_geometry` 应为 `atelier-occlusion-1`。27 个时点包含第 16 至 22 帧的四分之一帧采样和首尾帧。每眼十层分别核对顶点、投影面积和深度。以眼白开口判断露出范围，沿正面射线检查眼睑是否覆盖隐藏点。闭眼时再从两侧约 32° 检查九层眼片的顶点和三角形中心。可见点数不等于可见面积。
4. 使用 --diagnostics 后，在 `surfaces.json` 的 `eyelids.frame_error_m` 查看 18 个非整数帧。两份模型都以第一帧头部为基准，消去头部运动的插值差异，测量误差上限为 0.01 毫米。仍须复核整身 49 帧与手指权重。核验交付时要同时保留帧间偏差、白模和上色特写以及重开后测得的实际遮挡。
5. 使用 perform 时，脸颊的表情幅度沿下眼睑轮廓渐弱。交付重开时，`records/reopened.json` 的 `whites` 会逐帧核对双眼各 451 个点与脸部的距离，防止眼白在微笑时被脸颊遮住。第 24 帧是笑容峰值。
6. 以上检查仅适用于本工具的眼片布线和问候动作。遮挡射线不包括头发和描线。极端角度、远侧睫毛的轮廓、角色神态和个人审美仍需看图。当前没有独立转动的眼球、视线控制、口腔和语音同步。离线转台使用 GLB 材质近似预览，灯光和阴影以 Blender 工程为准。

### 1.1 的头脸白模与动态眼睑

需要能从侧面看出鼻唇结构的新角色，复制 [琥珀](kohaku-110.json) 或 [树](itsuki-110.json) 到任务目录。普通 anime 卡也可增加 `"face_form": {}`。保留已有的 portrait、silhouette、relief、construction、sculpt、physique 和 identity，缺省项按设计卡补齐。Q 版沿用原眼片方案。

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-110.json --out work/kohaku-white --diagnostics --size 640 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-110.json --out work/itsuki-white --diagnostics --size 640 --samples 12
python -X utf8 scripts/gallery.py work/kohaku-white work/itsuki-white --out work/heads.html --label 琥珀 --label 树
python -X utf8 scripts/quality.py status work/kohaku-white
```

初始值均为 1。先调 identity 的轮廓和 sculpt 的五官位置，再定局部厚度。用原画的斜侧或侧面判断嘴、下巴和鼻底之间的关系。单张正面图推测的深度要单独注明。

| face_form 字段 | 范围 | 查看部位 |
| --- | --- | --- |
| brow_ridge | 0.55–1.48 | 眉弓与上眼窝转折 |
| lid_rim | 0.72–1.26 | 睑缘宽度和卷入眼眶的弧度 |
| nose_wing | 0.76–1.22 | 鼻翼横向体积和鼻底切面 |
| lip_arch | 0.53–1.55 | 上唇弓与中央凹点 |
| upper_lip | 0.69–1.24 | 上唇体积 |
| lower_lip | 0.68–1.23 | 下唇体积 |
| chin_pad | 0.52–1.47 | 下唇下方至颏部的过渡 |

保留 31 张 portrait 视角，另加 6 张。skin_form、skin_profile、skin_lips 只渲染 SM_Face，检查素面体积。眼眶在独立脸部视图中没有眼片和描线。lid_open、lid_half、lid_shut 追踪同一只眼睛，分别在第 1、17.5、19 帧近看眼睑和睫毛。再用 face、halfblink、blink 检查双眼。纯诊断的 --no-render 不能启色。

clay.json 中的 face_form 以头高为单位。检查真实皮肤上的鼻底、左右鼻翼、唇沟与上下唇、颏部起伏和唇线贴合。在头骨坐标中重测 10 个时点的眼片与眼睑边界、睫毛截面以及实际形态键。每只眼的 16 个分件保留 Blink、SlideEarly 和 SlideLate，后两项只修正深度。交换文件只在整数帧采样，半帧由播放器插值。不要独立删去滑动修正或把 96 路基础通道当作 96 种表情。perform 的 Smile、Curious、Focus 仍是另外的表情。

在 face_form 动作版，鼻线跟随面部运动，眉线沿眉弓调整抬升幅度和深度。contacts.json 的 strokes 记录 49 帧中左右眉、鼻线、嘴缝和下唇各段中心与面部的前后距离。交付时会在重开的文件上复测。这项检查只覆盖描线中心。还要看斜侧、转头和抬眉的实际画面，确认眉毛末端、脸部饰物和头发没有相互遮挡。

脸部是连续闭口曲面，眼睑和眼片是可独立调整的分层网格。保留分件与局部顶点顺序便于复测，改变布线后需另做对应检查。这里没有可张开的嘴、牙齿、眼球转动或语音驱动。请单独复核发束压眼、眼神方向、耳饰、口角和不同角度的遮挡。新版本可以校验 1.0 的交付，旧母版无需重新生成。检查和交付依然按六阶段顺序执行。

### 0.14 的半闭眼与动作检查

新建 Q 版以及带 sculpt 的正常头身白模会在重开后检查双眼。查看 `clay.json` 中的 `blink_geometry`，在头部局部空间抽查第 1、17、17.5、18、19、20、20.5、21、22、49 帧的眼白、眼球轮廓、虹膜与瞳孔。每层应在脸部曲面前，投影面积随闭眼权重收拢。核对 `face`、`halfblink`、`blink` 和 `profile`，特别留意高光、睫毛和头发的遮挡。这里只检查模板的分层眼片，无法判断写实眼球或其他眨眼系统。

旧版 Q 版工程可保留原造型继续编辑。升级后直接新建会使用新眼片。要更新旧人物，先备份并核对手改记录，不要用新建工程覆盖。新 Q 版经前三项选择后，develop 会生成 9 张彩图，其中包含双眼近景。基础材料仍为纯色。Q 版的头身、发型和手指能力与正常比例不同。

对 perform、jacket 和带 --proof 的局改目录运行 `quality.py status`，还会直接读取 GLB 形态通道和取样时间，复核权重、露出分件、袖窿和高雕回位。仅 perform 进行新动作的两分辨率接触测试。仅在角色文件和审阅证据完全匹配时使用这些记录。

### 0.13 的面部、短发和发夹

复制 [琥珀的设计卡](kohaku-13.json) 后可直接运行。她是原创的成年海岸天文台值守员。身高和比例来自独立的 13 点坐标设计。这里没有从角色原画自动重建面部或衣物。

```sh
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-13.json --diagnostics --size 900 --samples 12 --out ../kohaku
python -X utf8 scripts/quality.py status ../kohaku
```

给正常头身的卡加 `"portrait": {}` 会连同 silhouette、relief、construction 一起启用，已有值优先。各参数默认 1。旧卡不加这个字段时保留原有形体。白模新增 temple 和 features 两个角度，共 31 张。前者朝发饰一侧看，后者从对侧看眉眼、鼻尖和唇形。旧卡保持原有视图数量。发夹的左右按角色本人。

| 参数 | 范围 | 白模里要看的变化 |
| --- | --- | --- |
| nose_tip | 0.72 至 1.32 | 鼻尖宽度和鼻翼过渡，鼻梁继续由 sculpt.bridge 控制 |
| eye_depth | 0.72 至 1.22 | 眼白、虹膜、瞳孔、高光和眼线离面部的深度。侧面看错层，闭眼看残留 |
| lip_volume | 0.66 至 1.30 | 唇峰和下唇下方的转折。比较安静与微笑时的嘴角 |
| cheek_plane | 0.65 至 1.30 | 颧颊和下颌之间的体块过渡。用面部斜侧观察 |
| bob_turn | 0.57 至 1.28 | 只调整 bob 主发束的内扣和末端弧度。再看耳后与衣领 |

打开 clay.json 的 portrait，逐眼检查眼白、眼轮廓、虹膜和瞳孔。从正面向中性几何投射，要求每个受测点都在面部前方且间距小于 0.014 个头长。允许刘海挡住至多 12% 的眼白采样点、4% 的其他受测眼片采样点。月牙发夹按发束表面拟合，要求方向一致，固定针与发束、月牙均有接触，月牙正面受遮挡的顶点不超过 4.5%，距头发最近点不超过 0.022 个头长、中位数小于 0.046 个头长。这些是本套模板的检查条件。故意遮眼或特殊饰件需要单独设计和验证。

带 portrait 的新卡在 satin 和 plum 模式下按面部环线的实际高度与周长分配 UV，烘焙时再反算到原来的脸部高度。查看 paint.json 中 SM_Face 的 stretch_p95。它是按三角面面积加权的方向拉伸比第 95 百分位，越接近 1 越均匀。portrait 展开超过 2.6 时会要求复查。不要用脸部的结果替代发壳、衣物或小件的检查。

自动检查只覆盖中性网格的上述部位。链条、耳坠、发束互相叠放、半闭眼、表情中的远眼与动态遮挡仍需看图。五官包含独立的可编辑眼片和描线。大幅侧转、对话口型、眼球转动和写实表情需要专项制作。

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

### 0.9 的三级人体高雕、掌指、肘袖与发束

新建可从 [Kaito](kaito-09.json)、[Nagi](nagi-09.json)、[Mizuki](mizuki-09.json) 或 [Akane](akane-09.json) 复制。旧 anime 设计卡只在副本中加入 `"relief": {}` 即可选用本版，程序会补齐缺少的 construction、physique 和 sculpt。原来填写的参数优先。删去 relief 并保留 construction 可按 0.8 结构重建。以上操作仅用于参数化新建，保留手工修改请从实际工程另存并用 clay 复查。Q 版不接受 relief。

```json
{
  "relief": {
    "torso": 1.04, "arms": 1.02, "legs": 1.03,
    "hands": 1.08, "nails": 0.96, "sleeve_fit": 1.02,
    "crease": 0.91, "layering": 1.09, "taper": 1.05
  }
}
```

九项都是相对系数，省略字段默认 1。先用 physique 调整体比例、construction 调基础曲面与衣物松量，再按区域少量修改。每次改动都要用新输出目录复查。

| 参数 | 范围 | 主要作用和复查位置 |
| --- | --- | --- |
| torso | 0.60～1.28 | 锁骨、胸廓、肩胛、脊沟、腹部与腰侧过渡 |
| arms | 0.66～1.22 | 肩峰下方、上臂、肘窝、前臂及腕骨 |
| legs | 0.65～1.24 | 大腿前侧、髌骨、膝后窝、小腿内外侧和胫骨 |
| hands | 0.68～1.22 | 掌弓、掌纹、掌骨、指节横纹与指腹。整体手长用 physique.hands |
| nails | 0.65～1.18 | 连续指尖曲面上的甲床和甲缘，拇指按自身方向转动 |
| sleeve_fit | 0.85～1.14 | 增大时收紧袖山局部，重点检查大臂后侧与腋下余量 |
| crease | 0.60～1.32 | 袖山、肘窝斜向压褶和袖口堆褶强度 |
| layering | 0.72～1.26 | 主次发束分离程度、发脊偏转与扭转 |
| taper | 0.78～1.22 | 发梢沿弧长渐细的区间与末端厚度。增大时更早收尖 |

#### 从母版继续雕刻

1. 另存 `character.blend`，在大纲中选择 `SM_Body`，保留多分辨率修改器在骨架前。视口一级 34,190 点，雕刻和渲染三级 547,010 点。控制网格 8,611 点。11 个面组为躯干及左右上肢、下肢、掌部、四指和拇指。可在雕刻模式按面组隔离。只看视口一级会省略细节。
2. 先看整身剪影，再看锁骨、肩胛、肘膝、虎口和甲缘。肩胯、头身和手长有问题时先修大形。程序按解剖位置塑造局部起伏，头和靴子独立，基础层止于鞋内。脸部沿用独立五官与眨眼形态键，脚趾、口腔及人物专属精雕需要另做。
3. 保留内部位移、面组、对象名、层级和指骨权重。手改后先保存新副本，再运行 `clay`，从整体复查。删除面组、切换层级、应用修改器或改变袖窿索引会使检查失效。更改拓扑应单独重新建立对应关系。
4. 生成的 `character.glb` 是中性一级动作模型。`sculpt.glb` 是三级静态贴身层，带有指向同级光滑参照的 Smooth 形态键。二者用于诊断，母版保留编辑能力。头发和衣片各自保留网格，未做动态解算。此阶段不生成专用 UV 贴图、烘焙法线或成品材质。

#### 29 张图与分级检查

在 0.8 的 19 张图之外，增加以下十张。打开单人 `review.html` 看全部角度，跨 0.8 与 0.9 对照可看 19 个共有角度。取景提醒出现时结合静置尺寸判断。

- `clavicle`、`knees`、`calves`、`reach` 分别看锁骨与胸腹、正侧膝关节、小腿后侧和抬臂时的肩肘。
- `nails`、`palm`、`grip` 分别看指甲与指节、掌弓与指腹、半握手里的虎口和拇指位置。双手同时摆姿，特写为角色右手。
- `elbow` 和 `cuff` 看抬臂的肘窝、袖山和静置时的袖口包边。`tips` 单独检查发束的分层和收尖。

`clay.json` 的 relief 在重新打开母版后，将三级表面与同一控制网格重算的无位移参照按顶点对齐，核对网格顺序和 11 个面组。regions 逐区记录均方根位移、最大位移和超过 0.03 毫米的点数。空位移、分区丢失、层级错误、结构交叉、缺少必需视角或证据不一致均会阻止造型确认。数值只用于核验几何，审美判断需要看图。

一级检查与下方 construction 范围一致，另加双手半握。带 `--diagnostics` 时增加 49 个整数帧的结构检查和 Blender 内 GLB 往返。三级检查静置、挥手、屈膝转头、双手半握四个姿势下的贴身层自交及其与标记衣片和头发的相交。屈膝和半握是临时验收姿势，未添加到挥手片段。检查不覆盖任意姿势、不同发束彼此、饰件与头脸或靴子间的全部接触。技术通过后仍需按各阶段实际复核。

### 可选的三级逐帧复查

要把三级贴身层的检查扩展到挥手途中，先用 `create --diagnostics` 生成带渲染的白模，再从技能根目录运行下列命令。将 blender 换成本机 Blender 可执行文件的路径。

```sh
python -B -X utf8 scripts/blender_slot.py scripts/sculpt_motion.py -- ../mizuki --out ../mizuki-motion.json
```

可以在 `--out` 之前并列多个名称不同的白模目录。输出必须是审阅目录之外的新 JSON，父目录须已存在。每个角色重开母版，在三级下逐帧检查 1 至 49 帧的非相邻面自交、贴身层与标记衣片及头发的相交，并核对第 23 帧有实际运动、第 49 帧全部顶点回到起点的误差不超过 0.01 毫米。每帧的 `max_motion_mm` 表示相对首帧的最大位移，抬手时数值会增大。遇到穿插时按 `hits` 里的对象名和帧号检查。报告中的 `blend_sha256` 用于对应母版。

这项检查耗时较长，按需要单独运行。它不保存工程、不写审阅决定，也不改变转台与动作 GLB 的显示层级。若修改过母版，先对另存的白模运行 `clay` 并复核，避免沿用旧报告。保留原始挥手动作并渲染全部视角时，也可直接用 `clay` 的新审阅目录来检查三级动作。这个独立检查不要求生成 GLB，未测 GLB 的工程仍显示 untested。

### 0.8 的衣下基础层、裁片与发束

需要沿用 0.8 时从 [Kaito](kaito-08.json)、[Nagi](nagi-08.json)、[Akane](akane-08.json) 或 [Mizuki](mizuki-08.json) 起步。旧 anime 卡可在副本中添加 `"construction": {}`，默认补齐 sculpt 和 physique，已填数值优先。同时省略 construction 和 relief 就沿用更早版本的几何。Q 版不接受这一组。不要用换卡重建覆盖手工修过的工程。

```json
{
  "construction": {
    "definition": 1.02, "ease": 1.02, "folds": 1,
    "volume": 1.01, "flow": 1.09, "part": -0.13, "flare": 1
  }
}
```

| 字段 | 范围 | 修改后优先看 |
| --- | --- | --- |
| definition | 0.65～1.35 | 锁骨、肩胛、胸廓、膝盖和小腿的起伏。用衣下基础层和肩背曲面核对 |
| ease | 0.8～1.3 | 上衣、袖子和长裤的松量。比较腋下、腰线与手腕 |
| folds | 0.5～1.4 | 衣身、袖子和下装褶皱起伏。核对肘窝、髋膝和裙摆 |
| volume | 0.9～1.15 | 发冠体积和发束宽度。检查脸侧和后脑 |
| flow | 0.72～1.28 | 发束走向与发梢摆幅。看转头时的鬓角、肩背和衣领 |
| part | −0.21～0.21 | 发缝偏移。负数向人物右侧，正数向人物左侧，过零会镜像刘海走向 |
| flare | 0.90～1.20 | orbit 和 haori 有效，调整裙摆展开程度。检查下摆内外层和屈膝姿态 |

part 默认 0，其他项默认 1。系数控制模板中的相对形变。先固定身高和头身，再调体型，随后逐项调松量、褶皱和头发。范围内的参数组合也可能需要返修。

- **人体**　`SM_Body` 是从颈根经肩背、手掌到十指，以及从骨盆到脚踝的连续闭合基础层。头和靴子独立。身体采用贴身衣形态，颈部和双手有独立材质槽。手指与掌部共享指蹼，五指逐节绑定。剥离外衣时保留基础层和头部，检查衣下肩宽、髋线、腕部和侧面重心。脚部止于鞋内，没有独立脚趾造型。
- **上装**　分别编辑 `SM_Front.L/R`、`SM_Back`、`SM_Underlap`、`SM_Sleeve.L/R` 和 `SM_Cuff.L/R`。外层和里层沿开口收边。袖山与袖窿各自保留顶点，改其中一侧时要同步对应边与权重。立领、翻领、围巾、袋口和腰带分件。装饰线和纽扣另算。
- **下装**　`SM_Trousers` 共用裆缝并保留内外层，褶皱沿髋部、膝弯与靴口变化。`SM_Skirt` 用变化的间距、褶深和前后落差塑造垂坠，另有内摆和饰边。裙摆以髋部和两腿的权重近似跟随。没有布料解算或可裁缝纸样。
- **发型**　沿引导路径构造带脊线、扭转和渐细发尖的独立网格。发冠、后脑主发束、过渡层和刘海可分件改形。长发部分发尾混合头与上躯干的权重。路径已转成网格，不含可实时重算的发丝系统。

#### 0.8 的 19 张白模图与结构检查

在通用 11 张视图外，整身新结构增加 8 张。先在 `front` 和 `foundation` 间切换，核对衣下比例。再看 `shoulders` 肩背、`hand` 手部、`panel` 外套裁片、`jacket` 穿着近景、`drape` 下装、`nape` 后脑及 `sleeves` 抬臂。跨版本比较页只展示共有视角。局部集合没有完整结构验收，不能启色。

`clay.json` 的 `construction` 记录独立网格、连通性、闭合要求、双层对应顶点的距离范围及各姿势的检查结果。间距单位为毫米，反映裁片控制点的配对距离，不能当成最小法向厚度。重排顶点、改变布线、应用修改器或改动关键对象名后，原索引可能失效，需要重新建立对应关系并复验。

1. 查看 `parts`、`paired_span_mm`、`geometry.blockers` 和 `construction.blockers`。基础层应为一张连续网格，30 根指骨均有权重。标记的结构件不得开边，衣片必须有内外两层。
2. 默认在静置、抬臂和临时屈膝转头下抽查。`create --diagnostics` 另查 1 至 49 帧和中性 GLB 本机往返。`poses` 中的 `armholes` 比对左右袖山与衣身变形后的外沿，对应点间隙超过 0.1 毫米、数据缺失或出现交叉都会阻止确认。检查预设袖子时每侧 38 对，含前后片端点。
3. `hits` 记录标记网格内部不共享顶点的面交叉、基础层对衣片和发束、发束对衣片、腰部前后片与下装的交叉。不同发束间的叠放、裁片相互缝合处、细饰、脸与靴子没有全面碰撞检查。另看衣物下陷、包裹关系、反折、发梢悬空、极端动作和审美问题。检查通过后仍要完成白模、精修与分件三项复核。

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

这里不接受 back、leg_scale 或 head_scale。按下文的通用字段填写颜色与参考图。运行后检查以下内容。

- `proportions.json` 从重开的分件工程读取静置网格，包含身高、头长、头身、含发饰总高和鞋底位置。核对报告与设计卡。含发饰高度用于检查构图。
- develop 生成的 `character.blend` 的三段明暗和边缘色由节点生成。GLB 保留基础色与标准材质，环境光和显示软件会影响观感。纯分色的 palette 不支持 finish 或 replay，wardrobe 只支持 Q 版礼裙。compact 可在副本上使用。
- 52 根 FK 骨骼含左右各 15 根指骨，姿态模式下可逐节旋转。动作按 24 fps 制作，第 19 帧眨眼，第 23 帧挥手，第 49 帧回位。保留动作副本再改姿势。没有 IK、自动口型、发衣物理或任意姿态防穿插。
- develop 在常规六张图外增加 face、profile 和 bust。有 sculpt 时另出半闭眼。blink 在正常比例版为近景。检查下颌、眼睑闭合、发梢与肩膀、手指、袖口和脚底。仅 create 加 --diagnostics 时提前提供中性导出。下文的重建、单独复查与文件保护说明也适用。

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

### 带图核对局部粗糙度

```powershell
python -X utf8 scripts/atelier.py finish ../ruri-paint/character.blend --target SM_Sleeve.L --roughness 0.19 --proof --out ../ruri-sheen
python -X utf8 scripts/atelier.py replay ../ruri-motion/character.blend --base ../ruri-paint/character.blend --edit ../ruri-sheen/candidate.blend --target SM_Sleeve.L --proof --out ../ruri-mixed
python -X utf8 scripts/atelier.py undo-finish ../ruri-mixed/candidate.blend --change ../ruri-mixed --proof --out ../ruri-undone
```

`SM_Sleeve.L` 在正面图的右侧，指人物本人的左袖。粗糙度影响反射。要改花纹、色彩或发光需选择相应材质层。先看 `review.json` 和同一镜头的局部、转面、全身。只在选定局改后使用 `replay`。它仅携带已经核对的粗糙度，保留当前版其他对象和动作。`undo-finish` 读取指定局改文件夹中的候选和清单，在当前工程的新副本中恢复原始网格材质链接。要求原材质仍在、局改只被目标槽占用、该对象和材质没有后续冲突。已有对象级覆盖、连续多次覆盖或材质被其他部件复用时应另行审查。

`--proof` 用于可见的已上色三级分件版，另做贴图、UV、粗糙度、双文件动作往返和三组图。检查 `difference.json` 中的解码像素差异。像素有变化只能说明画面不同，实际反射范围和美术意图仍需核对。省略此参数沿用局部字段检查。保留 `candidate.blend`、`inventory.json`、`reopened.json`、`review.json` 和输入版本。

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

## 用设计卡制作 Q 版角色

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/claude.json --out "../review/lady01" --size 800 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json "../review/lady01/rebuild.json" --out "../review/lady02" --no-render
```

另有 [飞行员 Ren](ren.json) 和 [水手装 Sora](sora.json) 两张可直接生成的示例卡。

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/ren.json --out ../review/ren --size 780 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/sora.json --out ../review/sora --size 780 --samples 12
```

将 [示例卡](claude.json) 复制到独立任务目录，按角色调整字段。只需标准 JSON。文字记录用于沟通和回查。造型由结构字段和脚本决定，改文字不会自动生成新的服装结构。

| 字段 | 取值与用途 |
| --- | --- |
| `name`、`request`、`inferred` | 必填。短名最多 36 个 UTF-8 字节，另两项分别说明需求、补全和简化的部分 |
| `hair`、`pin` | 长卷发 `cascade`、短发 `bob`、碎短发 `crop`、双丸子头 `buns`。花饰在人物本人左侧 `left` 或右侧 `right`，也可选护目镜 `goggles` 或无附加饰物 `none` |
| `back`、`expression` | 后腰蝴蝶结 `bow` 或 `plain`。微笑 `smile` 或安静 `quiet` |
| `outfit` | 礼裙 `gown`、飞行夹克与长裤 `pilot`、水手领与百褶裙 `sailor`。仅礼裙支持后腰蝴蝶结与 wardrobe 罩裙，另两种省略 back 时默认为 plain |
| `head_scale` | 0.76 至 1.06，等比调整头、脸、发型和头部饰物，含眨眼形态 |
| `width_scale` | 0.90 至 1.20，调整颈部以下横向尺寸，包含站距与双臂 |
| `leg_scale` | 0.85 至 1.55，调整踝上至髋部的高度，保持脚底位置 |
| `eye_scale` | 0.88 到 1.10，默认 1 |
| `palette` | 可选的六位 sRGB 十六进制值，不加井号。支持 hair、shadow、highlight、eyes、iris_light（虹膜亮部及同色宝石）、dress、ribbon、accent、gold、boots、skin |
| `references` | 可选。支持 front、side、back、sheet。每张图写 file、observed 和可选的 samples |

比例默认均为 1，应用到建模和骨骼静置坐标。旧卡沿用礼裙。比例、发型、衣物可交叉组合。生成后复查挥手时发梢和手、腰线与裙摆、护目镜和刘海。自动检查覆盖静置蒙皮和逐帧骨骼表情，无法保证任意组合和动画没有穿插。切换服装类型要从设计卡新建版本，无法自动迁移现有手工修改。

以下片段可合并到卡片。采样点按图像左上角为原点，横向向右，纵向向下，范围均为 0 至 1。选择不透明的色块内部，避开描边。每种颜色只指定一个来源，手填颜色与采色不能重复。

```json
{
  "references": {
    "sheet": {
      "file": "art/turnaround.png",
      "observed": "正侧背三视图，人物左耳上方有一朵花。",
      "samples": {"accent": [0.25, 0.123]}
    }
  }
}
```

路径相对于设计卡，也可以用本机绝对路径。每张 PNG 或 JPEG 最大 32 MiB。参考图打包进 .blend。sheet 要求宽高比 2:1，按正面、侧面、背面横排。它会创建三个默认禁用的 91 GUIDE 集合，分别启用对应集合并切换到 Compare.front、Compare.side 或 Compare.back 相机叠看。相机位置按示例版式预设，构图不同需手调。单张 front、side、back 仅打包和采色。原画不会随 GLB 导出。

- develop 的 `character.blend` 保留网格、材质、骨架、形态键和关键帧。`character.glb` 含一段 24 fps 的站立挥手，首尾同姿态。第 19 帧眨眼，第 23 帧抬手，第 49 帧回位。播放器应读取首个关键帧时间，避免从 0 秒起算造成一帧偏移。
- develop 的 `hero`、`front`、`side`、`back`、`wave`、`blink` 六张 PNG 用于人工检查。宽度 256 至 2048，采样 1 至 128。重点看正脸、剪影、发饰左右、裙摆与手臂穿插。
- `design.json` 记录已解析颜色和参考图摘要。`rebuild.json` 可以直接作为输入，保留最终颜色，省去原画和采样指令。它可重建模板造型，无法保留随后在 Blender 中的手工编辑。需要原画辅助线时使用原始卡和图片。
- `report.json` 记录动作和回位检查，审美选择单列。Q 版模板未制作手指分控、发丝与布料物理、各引擎控制器或移动端性能优化。

## 给已有礼裙添加两组独立附件

```powershell
python -X utf8 scripts/atelier.py wardrobe ../review/lady-color/character.blend --palette midnight --size 850 --samples 14 --out ../review/night
python -X utf8 scripts/atelier.py wardrobe ../review/lady-color/character.blend --palette apricot --no-render --out ../review/day
```

从兼容的上色分件版开始。示例假设已用 develop 生成 lady-color 目录。两种配色分别从同一份基准制作。保留角色的手调结果，避免用 rebuild.json 重建。输入应在模板空间内，有原始的 22 骨骨架、设计记录、关键裙面、袖口和靴子，外图已打包。重复安装、关键部件缺失、部分顶点数或面数变化会被拒绝。即使数量一致，人体改形、换拓扑或新动作仍可能穿插，需逐角度检查。

- `10   ATELIER` 包含罩裙、刺绣、珠饰和袖口。`11   ATELIER` 包含靴饰，长发时带附加卷发，有发饰时带装饰。各自在大纲视图切换显示器和相机图标，必要时从筛选器打开。都关闭可恢复原装。GLB 保存全部开启的状态，集合开关留在 Blender 里。
- `before.json`、`after.json` 记录网格、动作和材质等字段。`outfit.json`、`states.json` 记录新增件和五次可见状态检查。`base-report.json` 比对输入和重开后所有旧蒙皮网格、静置顶点和权重、逐帧骨骼与表情。`rig-report.json` 另查新工程和 GLB。两者通过后才生成 `report.json`。
- 默认除六张角色视图外还渲染 `base` 原装、`detail` 只开第二组与 `restored` 恢复两组。与 `hero` 同角度复核。加 `--no-render` 只跳过渲染。这是集合显隐，没有布料模拟、通用裁衣或穿脱动画。

## 在手改版本上复用已选的局部调整

```powershell
python -X utf8 scripts/atelier.py finish ../review/night/character.blend --target SM_AT_Cuff.L --roughness 0.78 --out ../review/cuff
python -X utf8 scripts/atelier.py replay ../review/hand-edited.blend --base ../review/night/character.blend --edit ../review/cuff/candidate.blend --target SM_AT_Cuff.L --slot 0 --out ../review/combined
```

第二条需要另备从夜蓝版手改的 `hand-edited.blend`。先核实三者确属同一角色和任务。基准、当前、局改版由操作者明确指定。脚本比较三者记录的对象和材质字段，只允许从旧候选提取一次独立粗糙度变化。在当前工程副本中重新执行局改，重开后对照当前版。当前目标对象、材质或骨架的记录已变化时拒绝写出新候选，检查 `review.json` 中的 blocked 原因。其他输入错误查看日志。放弃合入可回到手改版，单看旧候选可回到 cuff 目录。该操作不判断美术意图，不合并网格、贴图或任意工程差异。

## 合并部件并保留来源

```powershell
python -X utf8 scripts/atelier.py compact ../review/night/character.blend --out ../review/grouped
```

保留分件版供后续修改。输入应使用模板的可见、单材质、单集合、无对象动画的独立蒙皮网格和标准骨架修改器。允许匹配的细分设置。脚本在副本中应用细分，按集合与材质合并，形态键部件和新版双材质的 SM_Body 单独保留。`pieces.json` 将每个结果对象对应到原件列表。检查 `merge-report.json` 的数量、顶点、姿势与蒙皮，另查 GLB 的 `rig-report.json`。合并减少可操作的对象数，不承诺压缩、减面、提速或保留逐件编辑能力。合并后用相同相机和帧复看。

## 独立检查骨架与蒙皮

若问题是“动起来哪里不对”，先按[关节、接触与动画复核](rig-deformation.md)重现目标动作，分清姿势、权重、修形、外力和着色。下方命令核验交换文件。抓握是否贴合、释放后是否复原、玩家交互能否实时响应，须另留相应证据。

```powershell
python -X utf8 scripts/atelier.py rig-check "../review/lady01/character.blend" "../review/lady01/character.glb" --out "../review/audit01"
python -X utf8 -m unittest discover -s scripts -v
```

适用于单骨架、单个导入动作、整数帧边界、至多 600 帧的匹配工程。源工程使用当前时间轴，GLB 使用导入动作的实际范围。导入场景按 Blender 默认帧率读取，已用 24 fps 样例验证。其他帧率、重命名、合并网格或另做重定向时需另行核对。

1. 另起 Blender 进程分别读取两个文件，检查骨骼层级、局部静置矩阵和每个整数帧的世界姿态、形态键数值。矩阵元素与形态键绝对误差上限为 0.0005。
2. 核对每个蒙皮网格对应的骨骼，检查每个原始顶点有 1 到 4 个正权重且总和接近 1。把骨架切到静置状态，在起始帧读取经过修改器计算的顶点。双向匹配世界坐标和对应骨骼的权重，位置容差为 0.00001 场景单位，权重容差为 0.0001。允许缝线处重复顶点。此项不比较面连接和逐帧的变形后表面。
3. 带 atelier_anime 标记的正常比例工程通过前两项后，额外核对逐帧变形和手指权重。每帧对同名网格比较世界坐标，序号对应失败时按双向最近点检查，距离容差 0.00001 米。30 根指骨各需至少一个权重大于 0.05 的顶点。查看 `surfaces.json` 的最大偏差、网格和帧号。检查不判断穿插和面连接。坐标逐帧写入输出目录的临时文件，约需每帧每顶点 24 字节。检查结束后自动关闭清理。正常头身角色在 create 的诊断模式和 develop 中要求该项通过。
4. 阅读 `rig-report.json` 的 status、errors、max_abs_delta 和 skin.mismatched_meshes。两个 SHA-256 用于确认复查的文件。详细数据在 rig-source.json 和 rig-import.json。失败时保留副本排查。缺报告、非零退出或 fail 均不能判为通过。

这项检查只覆盖 Blender 本机往返。交付范围为模型生成与文件检查，不要求安装或运行游戏引擎。

## 盘点与局改

自然语言任务先在独立任务目录运行 `python -X utf8 scripts/brief.py --request "原始请求" --new ../task-001.json`。无匹配时先澄清。核对原话、保护项、授权及目标面区，保留 request_id，把实际适用的规则编号写入 selected_rules。先用 inspect 核对目标槽，再记录本轮获准尝试的范围。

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

## 结果解释

脚本以非零退出码表示失败。候选存在但报告缺失时视为未验证。若遇 Blender 版本变化，先用 demo 重新检查。引用库中的原用例是设计资料，编号可用于检索，勿将引用数量等同于端到端测试通过数量。
