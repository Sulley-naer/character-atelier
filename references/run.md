# 本地执行与复核

本版测试组合为 Windows、Python 3.10 以上标准库、Blender 5.3.1 和 Blender 自带的 glTF 导入导出功能。示例使用 Cycles CPU，不需要外部账号。在技能文件夹中调用以下命令。优先传 --blender 指向可执行文件，也可设置进程环境变量 BLENDER_EXE，或从 PATH 查找 Blender。每个 --out 必须指向全新、可写、非技能目录的路径，避免覆盖。

## 盘点与局改

```powershell
python -X utf8 scripts/atelier.py --blender "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" inspect "../examples/V1.blend" --out "../review/scan01"
python -X utf8 scripts/atelier.py --blender "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" finish "../examples/V1.blend" --target SM_Cuff.L --slot 0 --roughness 0.72 --out "../review/candidate01"
```

路径是示例。只在用户授权的可信副本上执行，关闭自动运行不等于系统级沙箱。每次开独立后台进程，禁止手工把 worker.py 放到用户打开的 Blender 窗口。源文件不会另存到原路径。每个子进程限时 20 分钟，失败读 workers.log，保留失败目录排查。

inspect 读取当前场景，输出 inventory.json。核对对象、材质槽、共享用户、骨架、表情、动作、外部图和库。名字相同或镜像位置不确定时，先在另一视角核实。模型若是交换格式，需在隔离工程试导入并核对匹配关系后才考虑编辑。

finish 作用于指定对象使用该材质槽的所有面，索引从 0 开始。只接受本地网格、直连输出的 Principled BSDF 及未驱动的固定粗糙度。脚本保守拒绝关联库、未打包外图、部分实例或生成副本情况。调用前另查重复使用的局部、镜像、几何节点、实例、模拟与特殊驱动。此命令不画遮罩，不修改贴图，不按人类语义自动认左右，也不调光。初次执行时确认整个槽都在许可范围内。

它把单独材质绑定在对象槽，保留原网格和旧材质，另存 candidate.blend，随后另启进程读取 reopened.json。review.json 的 field_check 只比较记录的字段。个别动画、程序节点、外部资源、物理、灯光和像素差异不在通用检查范围。用户项目仍需基于同一镜头和帧进行视觉及功能复核，未通过时不要交付候选。放弃候选可直接回到原文件。若已有其他新改动，按槽恢复原材质到新副本再验，不能用旧文件覆盖新成果。

## 自测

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
