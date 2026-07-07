# SMA 拮抗式驱动研究项目

这是一个围绕 **SMA 形状记忆合金丝拮抗式驱动平台** 的研究仓库，用来集中保存机械结构、控制代码、PINN/机器学习建模、实验说明和阶段性文档。

这个仓库的目标不是只存文件，而是把你的课题过程整理成一个能复现、能展示、能继续扩展的研究项目。

## 研究方向

- 拮抗式 SMA 双丝驱动结构设计
- 滑轨、活动墙、夹持结构等机械平台建模
- SMA 驱动硬件与控制代码说明
- 基于仿真/实验数据的 PINN 或物理启发神经网络建模
- 研究文档、图纸、汇报材料和阶段成果管理

## 目录说明

```text
cad/          OpenSCAD 等结构设计文件
docs/         课题说明、硬件说明、图纸、论文/简历等文档
scripts/      Python 脚本、Fusion 360 脚本、绘图和文档生成工具
sma_pinn/     SMA 神经网络建模与仿真实验
README.md     项目首页，也就是你现在看到的说明
```

## 当前重点

1. 完善 SMA 拮抗式驱动平台的机械结构。
2. 跑通 `sma_pinn/` 中的仿真数据生成和训练流程。
3. 用文档记录硬件连接、控制逻辑、实验数据和结果图。
4. 每完成一个阶段，就提交一次到 GitHub。

## 新手每天怎么用 GitHub

你只需要记住 3 个动作：

```bash
git status
git add .
git commit -m "写清楚这次改了什么"
git push
```

含义很简单：

- `git status`：看看哪些文件改了。
- `git add .`：把这次要保存的修改放进暂存区。
- `git commit -m "..."`：在本地保存一个版本。
- `git push`：把本地版本上传到 GitHub。

如果你不想自己敲命令，可以直接对 Codex 说：

```text
帮我提交并推送
```

## 常用入口

- [GitHub 新手使用小抄](docs/GITHUB_BEGINNER_GUIDE.md)
- [SMA PINN 建模说明](sma_pinn/README.md)
- [中心滑轨底座设计说明](docs/central_rail_base_module.md)
- [PINN 物理启发神经网络设计方案](docs/PINN_物理启发神经网络设计方案_拮抗式SMA.md)
- [SMA 双丝驱动代码与硬件对应说明](docs/SMA双丝驱动代码与硬件对应说明.md)

## 给未来自己的记录习惯

每次做完一个小阶段，建议写一句清楚的话再提交，例如：

```bash
git commit -m "补充 SMA 双丝驱动硬件说明"
git commit -m "更新 PINN 训练结果图"
git commit -m "增加活动墙 Fusion360 建模脚本"
```

这样以后回头看，你能知道每个版本发生了什么。
