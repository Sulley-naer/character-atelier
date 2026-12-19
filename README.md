# Character Atelier · 角色制作工坊

一个在本地 Blender 中制作和返修角色的 Codex Skill。示例角色 Mio 演示了一个具体问题：左右袖口、腰带和内搭共用材质时，如何只减弱左袖的反光，同时保留原来的动作和表情？

<p align="center"><img src="docs/wave.png" width="370" alt="Mio 戴黄色贝雷帽、穿青绿色雨衣，抬起左手"></p>

| 修改前 · 粗糙度 0.12 | 修改后 · 粗糙度 0.72 |
| :---: | :---: |
| ![左袖口有明显亮斑](docs/detail_before.png) | ![同机位下高光变柔和](docs/detail_after.png) |

## 试用

从 [Releases](https://github.com/Sulley-naer/character-atelier/releases/latest) 下载 `character-atelier-0.1.0.zip`。解压后将 `character-atelier` 文件夹放进你的 Codex 技能目录，确保 `SKILL.md` 在该文件夹第一层。也可直接在仓库根目录运行下方命令。

给 Codex 的请求示例：

> 请用 $character-atelier 检查我提供的 Blender 工程。只减弱角色本人左袖口的反光，保留颜色、右袖、腰带、脸和原动作。先确认范围，在新副本中试改。

### 本地复现

使用 Python 3.10+ 标准库、Blender 及其 glTF 导入导出功能。已在 Windows 和 Blender 5.3.1 上验证示例。命令行工具无需外部服务账号。使用 AI 客户端时，请另行确认其数据处理方式。

将 Blender 加入 PATH，或将环境变量 `BLENDER_EXE` 指向可执行文件。也可以在子命令前传入 `--blender "完整路径"`。在技能目录下依次运行：

```sh
python -X utf8 scripts/brief.py T25 T26
python -X utf8 scripts/atelier.py demo --out ../mio-demo --size 768 --samples 16
python -X utf8 scripts/atelier.py inspect ../mio-demo/V1.blend --out ../mio-scan
python -X utf8 scripts/atelier.py finish ../mio-demo/V1.blend --target SM_Cuff.L --slot 0 --roughness 0.72 --out ../mio-edit
```

每次运行都要使用新的输出目录。快速检查数据时给 `demo` 加 `--no-render`。要看材质对照请保留渲染。

打开 `V2.blend` 后按空格播放。第 19 帧眨眼，第 25 帧抬手。切换名称以 `06 COAT` 开头的集合可以在视口中显示或隐藏雨衣。按 F12 查看灯光下的效果。

## 当前能力

| 命令 | 结果 |
| --- | --- |
| `brief.py` | 检索 158 条制作规则与 64 个设计用例，支持创建任务草稿 |
| `inspect` | 读取当前场景的对象、骨架、形态键、动作、材质及外部依赖清单 |
| `finish` | 在指定网格对象的材质槽上独立修改粗糙度，另存并重开检查 |
| `demo` | 从零生成固定的原创样例、三版可编辑工程、GLB 和检查报告，包含未改与误改两组反例 |

### 使用边界

- `finish` 对所选对象中使用指定槽的所有面生效。只支持本地、直接连接的 Principled BSDF 和固定粗糙度。先确认选区，使用可信工程副本。
- `demo` 示范特定角色的衣物显隐、骨架跟随和局部返修。任意原画建模、任意人物自动换装和游戏控制仍需单独制作与验证。
- GLB 仅在 Blender 内完成重新导入与抽样检查。交付到游戏或其他应用前，需要用最终文件在目标环境复测。
- 64 个用例用于设计与评估，不能据此推断有 64 项自动化测试通过。对外分享结果前请检查日志和工程内嵌路径。

[技能入口](SKILL.md) · [运行与验收细节](references/run.md) · [规则库](references/rules.json)
