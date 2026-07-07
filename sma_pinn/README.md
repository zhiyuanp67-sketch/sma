# 拮抗式 SMA 物理启发神经网络初版

这个目录是你的拮抗式 SMA 平台的网络建模初版代码。当前版本不依赖 PyTorch，使用本机已有的 `numpy / scikit-learn / matplotlib`，可以先在 VSCode 里跑通完整流程。

## 1. 文件说明

- `simulate_data.py`  
  生成一份模拟的双丝拮抗 SMA 实验数据，用来先测试网络流程。

- `train_physics_informed_mlp.py`  
  训练物理启发 MLP 网络，输入包括 PWM、电流、电阻、焦耳热、左右功率差等特征，输出下一时刻位移。

- `data/sim_antagonistic_sma.csv`  
  模拟数据输出位置。

- `outputs/`  
  训练曲线、预测曲线、模型文件输出位置。

## 2. 先在 VSCode 终端运行

在 VSCode 里打开这个工作目录：

```text
C:\Users\21132\Documents\AGENTS。md
```

然后运行：

```bash
python sma_pinn/simulate_data.py
python sma_pinn/train_physics_informed_mlp.py
```

如果成功，会生成：

```text
sma_pinn/outputs/prediction_plot.png
sma_pinn/outputs/training_curve.png
sma_pinn/outputs/physics_residuals.txt
sma_pinn/outputs/sma_physics_informed_mlp.pkl
```

## 3. 后续替换真实实验数据

真实 CSV 建议列名保持为：

```text
t,u_l,u_r,i_l,i_r,v_l,v_r,r_l,r_r,x
```

含义：

- `t`：时间，秒
- `u_l`：左 SMA PWM，占空比 0~1
- `u_r`：右 SMA PWM，占空比 0~1
- `i_l`：左 SMA 电流，A
- `i_r`：右 SMA 电流，A
- `v_l`：左 SMA 电压，V
- `v_r`：右 SMA 电压，V
- `r_l`：左 SMA 电阻，Ohm
- `r_r`：右 SMA 电阻，Ohm
- `x`：磁栅尺位移，mm

真实数据准备好后，把路径传给训练脚本：

```bash
python sma_pinn/train_physics_informed_mlp.py --csv your_data.csv
```

