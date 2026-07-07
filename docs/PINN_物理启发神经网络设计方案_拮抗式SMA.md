# 拮抗式 SMA 实验平台的 PINN / 物理启发神经网络设计方案

## 1. 研究目标

本课题面向拮抗式形状记忆合金丝 SMA 驱动平台，建立一种结合实验数据和 SMA 物理机理的物理启发神经网络模型。

核心目标不是单纯拟合位移曲线，而是同时利用：

- 双路 SMA 加热输入
- 电流、电压、电阻采集
- 磁栅尺位移测量
- SMA 电-热-相变-力学耦合规律

建立可用于位移预测、状态估计和后续闭环控制的模型。

最终模型服务于两个层面：

1. 实验平台层面：实现拮抗式 SMA 滑块位移建模和控制。
2. 机器人应用层面：为后续六足机器人腿部关节驱动提供可控、可解释的 SMA 驱动单元。

## 2. 网络输入

建议输入采用时间序列窗口，而不是单点输入。

在时刻 `t`，网络输入可以写为：

```text
z(t) = [u_L(t), u_R(t), I_L(t), I_R(t), V_L(t), V_R(t), R_L(t), R_R(t), x(t), t]
```

其中：

- `u_L(t)`：左侧 SMA PWM 占空比
- `u_R(t)`：右侧 SMA PWM 占空比
- `I_L(t)`：左侧 SMA 电流
- `I_R(t)`：右侧 SMA 电流
- `V_L(t)`：左侧 SMA 等效电压
- `V_R(t)`：右侧 SMA 等效电压
- `R_L(t)`：左侧 SMA 电阻
- `R_R(t)`：右侧 SMA 电阻
- `x(t)`：磁栅尺测得的滑块位移
- `t`：时间

实际训练时建议使用滑动窗口：

```text
Z(t) = [z(t-N), ..., z(t-2), z(t-1), z(t)]
```

这样可以让网络学习 SMA 的热滞后、相变滞回和冷却过程。

## 3. 网络输出

网络主要输出：

```text
x_hat(t+1)
```

即下一时刻滑块位移预测值。

同时建议增加隐含物理状态输出：

```text
T_L_hat(t), T_R_hat(t)
xi_L_hat(t), xi_R_hat(t)
F_L_hat(t), F_R_hat(t)
```

含义如下：

- `T_L_hat, T_R_hat`：左右 SMA 等效温度
- `xi_L_hat, xi_R_hat`：左右 SMA 相变状态变量，可理解为马氏体相分数或等效相变状态
- `F_L_hat, F_R_hat`：左右 SMA 产生的等效拉力

这些变量不一定全部有真实传感器测量值，但可以通过物理约束参与训练，使模型更符合 SMA 机理。

## 4. 网络结构

推荐采用如下结构：

```text
实验输入与传感数据
        ↓
时间窗口构造
        ↓
特征编码层
        ↓
时序网络层
        ↓
隐含物理状态层
        ↓
位移预测输出
```

具体可选结构：

1. 初始版本：MLP + 时间窗口输入
2. 改进版本：GRU / LSTM
3. 论文增强版本：TCN 或 Neural ODE 风格状态更新

考虑你现在需要尽快完成实验和论文，建议第一版使用：

```text
MLP + 滑动窗口 + 物理损失
```

后续再扩展为：

```text
GRU + PINN loss
```

## 5. 物理启发约束

### 5.1 电热约束

SMA 加热主要来自焦耳热：

```text
P = I^2 R
```

可建立热平衡残差：

```text
C dT/dt = I^2 R - hA(T - T_a)
```

对应损失：

```text
L_thermal = || C dT_hat/dt - I^2R + hA(T_hat - T_a) ||^2
```

这个约束的意义是：

网络预测的温度变化不能完全乱来，必须和电流、电阻、散热趋势一致。

### 5.2 电阻-相变约束

SMA 电阻随温度和相变状态变化。实验中虽然不一定直接测相分数，但可以用电阻变化作为相变代理量。

可写为：

```text
R = f(T, xi)
```

对应损失：

```text
L_resistance = || R_hat - R_measured ||^2
```

其中：

```text
R_measured = V / I
```

这个约束对你的课题很关键，因为你可以把 SMA 电阻作为自感知信息，用来估计位移和状态。

### 5.3 拮抗力平衡约束

你的平台是左右拮抗式结构，因此滑块运动由左右 SMA 拉力差决定：

```text
m x_ddot + c x_dot + kx = F_L - F_R - F_load
```

如果暂时不加外部负载，可简化为：

```text
m x_ddot + c x_dot + kx = F_L - F_R
```

对应损失：

```text
L_force = || m x_hat_ddot + c x_hat_dot + kx_hat - (F_L_hat - F_R_hat) ||^2
```

这个约束能体现你的平台和单根 SMA 实验的区别，也是论文创新点之一。

### 5.4 对称性约束

左右 SMA 结构基本对称，因此在相同预紧、相同加热条件下，左右响应应具有近似对称性。

可以加入：

```text
L_sym = || response_L - response_R ||^2
```

或者在数据设计中做左右互换实验，用于增强泛化性。

### 5.5 边界与安全约束

加入物理边界：

```text
I >= 0
T_min <= T <= T_max
x_min <= x <= x_max
0 <= u_L, u_R <= 1
```

对应损失：

```text
L_boundary
```

这可以防止网络预测出明显不合理的温度、位移或状态。

## 6. 总损失函数

最终损失函数建议写为：

```text
L = L_data
  + lambda_1 L_thermal
  + lambda_2 L_resistance
  + lambda_3 L_force
  + lambda_4 L_boundary
  + lambda_5 L_smooth
```

其中：

- `L_data`：位移、电流、电阻等实验数据误差
- `L_thermal`：电热平衡约束
- `L_resistance`：电阻-相变相关约束
- `L_force`：拮抗式力平衡约束
- `L_boundary`：边界和安全约束
- `L_smooth`：位移、温度、状态变化平滑性约束

第一阶段可以先使用：

```text
L = L_data + lambda_1 L_resistance + lambda_2 L_smooth
```

等实验数据稳定后，再加入热约束和力平衡约束。

## 7. 实验数据采集方案

### 7.1 单侧 SMA 标定实验

先固定一侧，只加热左侧 SMA：

```text
u_L = step / sine / random PWM
u_R = 0
```

采集：

- `I_L`
- `R_L`
- `x`
- 时间 `t`

然后换右侧重复。

目的：

建立左右 SMA 单独响应特性。

### 7.2 双侧拮抗实验

设计输入：

```text
u_L = 变化输入
u_R = 反向变化输入
```

例如：

```text
u_L = 0.6, u_R = 0.2
u_L = 0.2, u_R = 0.6
u_L = chirp, u_R = 1 - chirp
```

采集：

- `I_L, I_R`
- `R_L, R_R`
- `x`
- `PWM_L, PWM_R`

目的：

学习左右 SMA 拮抗耦合关系。

### 7.3 闭环控制验证实验

给定位移目标：

```text
x_target = 0 mm, ±1 mm, ±2 mm ...
```

控制器根据模型输出 PWM：

```text
e = x_target - x
PWM_L, PWM_R = controller(e, model_state)
```

比较：

- 传统 PID
- 数据驱动网络
- PINN / 物理启发网络

## 8. 论文创新点表达

可以从下面三个方面组织：

1. 搭建了面向拮抗式 SMA 驱动的实验平台，实现双丝电流、电阻和位移同步采集。
2. 提出融合电阻自感知和磁栅尺位移反馈的 SMA 状态估计方法。
3. 构建引入电热约束、相变相关约束和拮抗力平衡约束的物理启发神经网络，提高位移预测和控制稳定性。

## 9. 推荐网络图说明

对应框架图文件：

```text
docs/pinn_sma_antagonistic_architecture.svg
```

该图可以作为论文中的方法框架图基础，后续可进一步美化为：

```text
Figure 1. Physics-informed neural network framework for antagonistic SMA actuator.
```

