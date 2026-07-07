# SMA PINN / 物理启发神经网络建模

这个目录用于保存 SMA 拮抗式驱动平台的仿真数据、训练代码和输出结果。

目前版本先使用 `numpy`、`scikit-learn` 和 `matplotlib` 跑通完整流程，方便新手先理解“数据 -> 训练 -> 结果图”的过程。

## 文件说明

```text
simulate_data.py                 生成一份模拟的双丝拮抗 SMA 数据
train_physics_informed_mlp.py    训练物理启发 MLP 模型
data/                            输入数据
outputs/                         训练曲线、预测图、模型文件和残差结果
```

## 运行方法

在项目根目录打开终端：

```bash
python sma_pinn/simulate_data.py
python sma_pinn/train_physics_informed_mlp.py
```

成功后会生成或更新：

```text
sma_pinn/outputs/prediction_plot.png
sma_pinn/outputs/training_curve.png
sma_pinn/outputs/physics_residuals.txt
sma_pinn/outputs/sma_physics_informed_mlp.pkl
```

## 数据格式

真实实验数据建议使用 CSV，并保持这些列名：

```text
t,u_l,u_r,i_l,i_r,v_l,v_r,r_l,r_r,x
```

含义：

- `t`：时间，单位秒
- `u_l`：左侧 SMA PWM 占空比，范围 0 到 1
- `u_r`：右侧 SMA PWM 占空比，范围 0 到 1
- `i_l`：左侧 SMA 电流，单位 A
- `i_r`：右侧 SMA 电流，单位 A
- `v_l`：左侧 SMA 电压，单位 V
- `v_r`：右侧 SMA 电压，单位 V
- `r_l`：左侧 SMA 电阻，单位 Ohm
- `r_r`：右侧 SMA 电阻，单位 Ohm
- `x`：滑块位移，建议单位 mm

有真实数据后，可以这样训练：

```bash
python sma_pinn/train_physics_informed_mlp.py --csv your_data.csv
```

## 建议的研究记录方式

每次训练后，记录三件事：

- 数据来源：仿真数据还是真实实验数据
- 主要参数：采样频率、PWM 范围、训练脚本版本
- 结果位置：预测图、训练曲线、残差文件
