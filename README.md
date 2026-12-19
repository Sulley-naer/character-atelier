# Character Atelier · 角色制作工坊

一个在本地 Blender 中制作和返修角色的 Codex Skill。v0.6.0 为 6.8 到 8 头身的日系人物增加 12 个独立的五官和体型参数。新增成年男性邮差、偏分短发和斜襟制服。正常比例使用带独立手指的 52 骨骨架，Q 版继续使用 22 骨骨架。保留旧版设计卡、可拆罩裙、局部材质返修和合并网格。交付范围为角色模型和本地文件检查。

## 从造型开始

| 示例卡 | 造型 |
| --- | --- |
| [Kaito](references/kaito.json) | 183 cm · 7.7 头身，宽肩、方下颌、浓眉与狭长眼 |
| [Nagi](references/nagi.json) | 183 cm · 7.7 头身，同款夜航制服，窄肩、尖下巴、细眉与圆眼 |
| [Mizuki](references/mizuki.json) | 168 cm · 7.25 头身，深蓝长发、月牙发饰与星轨裙 |
| [Akane](references/akane.json) | 175 cm · 7.65 头身，栗红短发、短外套与长裤 |
| [Claude](references/claude.json) | 长卷发、礼裙、花饰 |
| [Ren](references/ren.json) | 碎短发、护目镜、飞行夹克、长裤 |
| [Sora](references/sora.json) | 双丸子头、水手领、百褶裙 |

正常比例用 `style: anime`，三种发型和三套服装可以交叉组合。Kaito 和 Nagi 的身高、服装、发型、颜色、表情和相机相同。分别生成两张卡，比较 face、profile 和 front 图，以及 proportions.json 中的 traits。复制 identity 到其他正常头身设计卡即可复用相对比例。具体数值范围见[设计说明](references/run.md)。

```sh
python -X utf8 scripts/atelier.py create references/kaito.json --out ../kaito --size 900 --samples 8
python -X utf8 scripts/atelier.py create references/nagi.json --out ../nagi --size 900 --samples 8
python -X utf8 scripts/atelier.py create references/mizuki.json --out ../mizuki --size 900 --samples 12
python -X utf8 scripts/atelier.py create references/akane.json --out ../akane --size 900 --samples 12
```

在 `proportions.json` 查看鞋底到头顶的高度和含发高度。九张渲染包含脸部与侧脸特写。Blender 保留三段色材质，导出的 GLB 使用标准基础材质。手指可以在姿态模式下逐节旋转。当前没有自动 IK、口型和发衣物理。罩裙、粗糙度返修各有适用条件，不能直接套到新款分色服装上。

## 沿用 Q 版设计卡

```sh
python -X utf8 scripts/atelier.py create references/ren.json --out ../pilot --size 780 --samples 12
python -X utf8 scripts/atelier.py create references/sora.json --out ../sailor --size 780 --samples 12
```

复制任一 Q 版设计卡，独立修改 `hair`、`outfit`、`pin`、`head_scale`、`leg_scale` 和 `width_scale`。将礼裙换成其他衣服时去掉 `back` 或设成 `plain`。脚本同步调整头部形态键、骨骼和相机构图。先看完整六视图再决定是否继续调整。

## 制作一位 Q 版礼裙角色

复制 [示例设计卡](references/claude.json)，调整发型、眼睛、表情、发饰、后腰蝴蝶结和配色。也可以添加自己的本地参考图、采色点和观察记录。角色由参数和建模脚本生成，原画的结构仍需人工解读。[设计卡字段与验收方法](references/run.md)

```sh
python -X utf8 scripts/atelier.py create references/claude.json --out ../dress-01 --size 800 --samples 12
python -X utf8 scripts/atelier.py rig-check ../dress-01/character.blend ../dress-01/character.glb --out ../audit-01
```

打开 `character.blend`，第 19 帧看眨眼，第 23 帧看挥手，第 49 帧看回位。第一条命令已自动检查导出的 GLB。第二条用于独立复查，例如换过导出设置后重新核对文件。每次运行请使用新的输出目录。

## 在原角色上加新装

从上面的分件版继续，在新目录试做夜蓝罩裙。想看杏橙色时，从同一份分件版另跑一次，改用 `--palette apricot` 和新目录。

```sh
python -X utf8 scripts/atelier.py wardrobe ../dress-01/character.blend --palette midnight --out ../night-01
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

可从仓库直接使用当前代码，或从 [Releases](https://github.com/Sulley-naer/character-atelier/releases/latest) 下载对应版本的安装包。解压后将 `character-atelier` 文件夹放进你的 Codex 技能目录，确保 `SKILL.md` 在该文件夹第一层。也可直接在仓库根目录运行下方命令。

可以这样请 Codex 帮忙

> 请用 $character-atelier 检查我提供的 Blender 工程。只减弱角色本人左袖口的反光，保留颜色、右袖、腰带、脸和原动作。先确认范围，在新副本中试改。

### 本地复现

使用 Python 3.10+ 标准库、Blender 及其 glTF 导入导出功能。已在 Windows 和 Blender 5.3.1 上验证示例。命令行工具无需外部服务账号。使用 AI 客户端时，请另行确认其数据处理方式。

将 Blender 加入 PATH，或将环境变量 `BLENDER_EXE` 指向可执行文件。也可以在子命令前传入 `--blender "完整路径"`。以下命令在技能目录运行。

```sh
python -X utf8 scripts/brief.py T25 T26
python -X utf8 scripts/atelier.py demo --out ../mio-demo --size 768 --samples 16
python -X utf8 scripts/atelier.py inspect ../mio-demo/V1.blend --out ../mio-scan
python -X utf8 scripts/atelier.py finish ../mio-demo/V1.blend --target SM_Cuff.L --slot 0 --roughness 0.72 --out ../mio-edit
```

每次运行都要使用新的输出目录。快速检查数据时给 `demo`、`create` 或 `wardrobe` 加 `--no-render`。要看材质对照请保留渲染。

打开 `V2.blend` 后按空格播放。第 19 帧眨眼，第 25 帧抬手。切换名称以 `06 COAT` 开头的集合可以在视口中显示或隐藏雨衣。按 F12 查看灯光下的效果。

## 当前能力

| 命令 | 结果 |
| --- | --- |
| `brief.py` | 检索 158 条制作规则与 64 个设计用例，支持创建任务草稿 |
| `create` | 从设计卡生成正常头身角色（九张视图）或 Q 版角色（六张视图）、可选参考图辅助相机、GLB、重建卡和检查报告 |
| `wardrobe` | 从兼容的分件工程加装罩裙和配饰，检查旧对象、可见状态、旧骨架与导出文件 |
| `replay` | 对照三份工程，单独复用一次粗糙度调整，目标已变时停止 |
| `compact` | 保留带形态键的网格，按集合和材质合并兼容部件，输出来源映射和检查报告 |
| `rig-check` | 复核单骨架单片段的静置与逐帧矩阵、顶点权重、形态键和动作范围 |
| `inspect` | 读取当前场景的对象、骨架、形态键、动作、材质及外部依赖清单 |
| `finish` | 在指定网格对象的材质槽上独立修改粗糙度，另存并重开检查 |
| `demo` | 从零生成固定的原创样例、三版可编辑工程、GLB 和检查报告，包含未改与误改两组反例 |

### 使用边界

- `compact` 可用于本工具的分件模板，`wardrobe` 罩裙仅支持礼裙。附件使用模板坐标，身体改形后要人工检查穿插。合并应用细分，文件可能更大。保留原分件工程用于局改。
- `finish` 对所选对象中使用指定槽的所有面生效。只支持本地、直接连接的 Principled BSDF 和固定粗糙度。先确认选区，使用可信工程副本。
- `demo` 示范特定角色的衣物显隐、骨架跟随和局部返修。任意原画建模、任意人物自动换装和游戏控制仍需单独制作与验证。
- `rig-check` 在 Blender 中重新导入，检查每个整数帧和静置蒙皮。正常头身模板还核对变形后的网格位置与指骨权重，超出检查规模时报告 skipped。报告只覆盖本地模型文件，不判断游戏引擎兼容性。
- 64 个用例用于设计与评估，不能据此推断有 64 项自动化测试通过。对外分享结果前请检查日志、工程内嵌路径和打包的参考图。
- `create` 的 Q 版分支使用 Q 版人形模板与预设部件，支持三套服装和四种发型。当前头发随头部运动，手指不能独立摆姿，服装未做物理模拟。使用 `python -X utf8 scripts/test_atelier.py -v` 可检查设计卡、旧件保护、合并映射、局改冲突和骨架对比逻辑，无需启动 Blender。

[技能入口](SKILL.md) · [运行与验收细节](references/run.md) · [规则库](references/rules.json)
