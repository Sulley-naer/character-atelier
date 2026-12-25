# Sculta 单件试做与白模复核

新建和二改都先回到[当前模型的三视图](three-view.md#三视图优化)。当原画上有可辨认的独立硬质部件，并且要反复改尺寸、开孔或边角时，可走这一条路径。腰扣是示例，不能把它当作所有角色的默认装备。原图没有依据、任务只要求分析，或者现有形体已经符合标准时，停在对照记录。

有合适的本地版本时优先试做单件。只允许在副本补回一个有依据的缺件，或纠偏本流程创建且仍可安全替换的同名白模件。不要为简单形状强装依赖。人物、布料、头发与骨架仍在 Blender 完成。无计划试样限预览，不允许直接导入 GLB 绕过检查。

## 本地准备

只用 [Sculta v0.5.0](https://github.com/wrong-nebula/sculta/tree/v0.5.0) 的本地命令行。上游以 GPL-3.0-or-later 发布。本仓库不内置上游程序，不调用付费接口、不上传模型或图片、不启动 MCP 服务。Sculta 只收到一段几何表达式。以下命令在技能根目录执行，每个输出都要用新目录。普通 Blender 任务可直接跳过本节。

先尝试 `doctor`。没有运行时，且用户希望启用时，从上游获取 [v0.5.0 源码 ZIP](https://github.com/wrong-nebula/sculta/archive/refs/tags/v0.5.0.zip)，或使用已有的原始源码目录。用本机 Node.js 18 以上版本运行 WASM。只复制校验通过的七个文件，包含许可证。不要覆盖现有目录。保留下载的源码以便复现。

```powershell
python -B -X utf8 scripts/atelier.py sculta setup ../sculta-0.5.0.zip --out ../sculta-0.5.0
python -B -X utf8 scripts/atelier.py sculta doctor
```

默认从技能同级的 `sculta-0.5.0/bin/sculta.mjs` 查找，再查 PATH。自定义路径用 `--engine` 或进程变量 `SCULTA_CLI`，Node 可执行文件用 `--node` 或 `SCULTA_NODE`。显式路径优先，仅使用可信本地程序。`doctor` 核对版本，不能代替实际试做。Blender 5.3 会把输出路径中的花括号当作模板，工作目录请选不含花括号的普通路径。若缺少环境或版本不符，保留常规 Blender 方案。不要自动改全局安装或跳过审阅。

## 先看单件

```powershell
python -B -X utf8 scripts/atelier.py sculta build references/sculta-clasp.json --out ../sample-clasp
```

复制[示例配件卡](sculta-clasp.json)到项目目录再改。`object` 是精确物件名。`size_mm` 为旋转前 X、Y、Z 方向的外包尺寸，单位毫米。`pipe` 是一个单行表达式。示例先生成盒体，竖边倒角，再减去贯穿盒体的长方孔。只支持受限的本地几何运算。不要提交脚本、场景、外部文件、整个人物 GLB 或材质。

先看 `front.png`、`side.png` 和 `back.png`，确认孔洞、厚度及方向，再查 `part.json` 的实测尺寸、三角形数和证据。严格布尔检查出现警告、输出断开或尺寸不符时，先修配件卡。单件图是几何预览，不能替代角色三视图。未带计划生成的试样不能直接装回角色。

## 补回原画缺件

先打开母版审阅目录的 `three-view.html`。以下假设 `../base` 已有原始正侧背图且正面证实缺件。只有单图时，其他面明确写出“推断”，合图按实际可见区域记录。没有原图证据不能补回。用真实观察、物件名、坐标和骨骼替换全部示例值。

```powershell
python -B -X utf8 scripts/threeview.py plan ../base --kind restore --part Atelier_Clasp --basis front --front "参考图腰带正中有矩形扣，母版仅有一条腰带" --side "侧面腰带厚度稳定，保留胸前结饰" --back "背面腰带边缘连续，没有多余结构" --issue "正面腰带缺少原图开孔的长方形扣件" --action "仅补回腰带正中缺少的单个扣件" --protect "保留服装、骨骼、脸部与背面结构" --visible "原图正面腰带中间的矩形外框和开孔" --allow-object Atelier_Clasp --out ../restore.json
python -B -X utf8 scripts/atelier.py sculta build references/sculta-clasp.json --plan ../restore.json --out ../clasp
python -B -X utf8 scripts/atelier.py sculta fit ../clasp --plan ../restore.json --position 0 -0.215 1.1935 --rig ARM_Sora --bone spine_01 --out ../fit
```

- `fit` 从计划定位已冻结的源工程。只支持完整角色、Blender 一单位一米。禁止混用删件、设计卡字段或局部集合。重测沿用原始机位、静置帧和分辨率。配置 Blender 的方法见[执行说明](run.md)。
- `--position` 是配件原点的 Blender 世界坐标，单位**米**。`--rotation` 为可选 XYZ 角度，单位度。Agent 先测量真实锚点和朝向，检查几何表达式是否偏离其原点。有骨架时核实实际变形骨并同时传 `--rig`、`--bone`，全件绑定到单根骨骼。没有骨架的静态模型省略两项。需要跨关节变形、表情或已有复杂绑定时，转回 Blender 专项处理。
- 游戏和动作目标沿用原有诊断要求。`--diagnostics` 适用于支持工作台动作检查的母版。技术失败时保留诊断并退回上一个有效版本，不能改目标、降标准、绕开检查或把试样改作成品。

## 纠偏和验收

确定已有配件的偏差后，从**上一次有效审阅目录**重新制定 `--kind correct` 计划。`--part` 写实际物件名，不传 `--visible`、`--allow-object` 或删件参数。用新尺寸或结构的卡重新 `build --plan`，再 `fit --plan` 到新目录。纠偏沿用原位置与绑定，不能传位置、旋转或骨骼。只替换此流程生成的未再加工白模网格。遇到外来同名件、共享网格、材质、UV、形态键、复杂修改器或手工改动时，保留原件，改用 Blender 副本局改。

`character.blend` 是候选副本。核对 `sculta-fit.json` 与 `sculta-reopen.json`，保留 `sculta/` 内的配件来源、三张预览和 GLB。以 `three-view.html` 比较原图、首版、改前、本版，检查正面孔洞、侧面离身距离、背部保护范围、目标动作时的遮挡和穿插。尺寸对、网格闭合、文件可重开仍然不能证明造型合格。未改善就退回。合格后仍按原有白模审阅流程逐项记录，不自动通过。只用本版工程继续返修，勿重新套模板丢失配件。

该通道只生成无材质的单件白模。材质、UV、碰撞、动态穿插、LOD、导出预算与引擎适配继续按用途单独验证。未验证的复杂角色或最终交付不能据此宣称达标。

## 开发复测

在仓库根目录设置好 `BLENDER_EXE` 和 Sculta 环境，显式指定的程序路径使用绝对路径。运行 `python -B -X utf8 tools/check-sculta.py`。脚本在临时目录创建带单骨架的简化模型和有扣件的参考模型，走正式命令生成三视图、拒绝错误骨骼、补回配件、再替换同名网格。检查保存重开、绑定、保护范围和未放行状态，结束时清理本轮测试目录。这个测试不需要用户模型。它不能替代角色实际动作和美术验收。

为方便 Agent 读取，`sculta` 子命令成功时向标准输出写一份 JSON，`fit` 的 Blender 进度与诊断输出写到标准错误流。先核对退出码，再读 `review`、`ready_to_develop` 和 `comparison`。退出码为零只表示当前命令成功。
