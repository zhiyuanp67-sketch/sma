# GitHub 新手使用小抄

这份小抄只讲你当前课题最常用的操作。

## 1. 看当前状态

```bash
git status
```

你会看到哪些文件被修改、哪些文件还没有提交。

## 2. 保存一次阶段成果

```bash
git add .
git commit -m "说明这次改了什么"
```

例子：

```bash
git commit -m "整理 SMA 项目 README"
```

这一步是在电脑本地保存一个版本。

## 3. 上传到 GitHub

```bash
git push
```

这一步会把本地版本上传到 GitHub。

## 4. 从 GitHub 拉取最新版本

如果以后你换电脑，或者 GitHub 上有更新，可以运行：

```bash
git pull
```

## 5. 最推荐的新手工作流

每次改完一小块，就按这个顺序：

```bash
git status
git add .
git commit -m "一句话说明本次修改"
git push
```

## 6. 提交信息怎么写

提交信息要让未来的你看得懂。

好的例子：

```text
补充 SMA 双丝驱动硬件说明
更新 PINN 训练结果图
增加活动墙 Fusion360 脚本
整理项目 README
```

不推荐：

```text
改了
update
111
final
```

## 7. 你可以直接让 Codex 帮你做

以后你可以直接说：

```text
帮我看看哪些文件改了
帮我提交并推送
帮我把 README 整理一下
帮我创建一个实验记录文档
```

我会先检查状态，再帮你提交到 GitHub。
