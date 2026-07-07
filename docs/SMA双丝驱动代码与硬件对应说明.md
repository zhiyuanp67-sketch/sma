# SMA 双丝拮抗驱动板：代码如何调动硬件

这份说明用来理解你师兄这套代码和你现在画的硬件之间的关系。核心逻辑很简单：

> 电脑/RS485 发送命令 → ESP32 收到命令 → 打开总电源 → 选择采样函数 → ADS1115 采电压/电流 → 超流就关断 → 到时间自动断电。

---

## 1. 整块板的角色分工

| 硬件/模块 | 代码里对应什么 | 作用 |
|---|---|---|
| ESP32-PICO-D4 | 主程序 `setup()` / `loop()` | 整块板的大脑，接收命令、控制加热、读取数据 |
| RS485芯片 U9 | `rs485serial` / `RS485_Bus_Init()` | 让电脑或上位机能通过 RS485 和板子通信 |
| 高边电源开关 Q2 + U15 | `PWRUP_IO` / `BusPowerUp()` / `BusPowerDown()` | 控制 SMA 加热总电源 `VCC2` 是否打开 |
| ADS1115 U6 | `ChannelADCActVolGet()` | 读取电流、电源电压等模拟量 |
| AD8226 U13/U14 | 硬件放大，不直接写代码 | 把采样电阻上的小电压放大给 ADS1115 |
| R_SENSE_L/R | `currCH1/currCH2` 计算来源 | 通过电阻压降计算 SMA 电流 |
| RUN_LED | `LED_Toggle()` / `RUN_LED_IO` | 显示板子运行状态 |
| SMA 左右丝接口 | CH1 / CH2 / DUALCH 命令 | 接左右两根 SMA 合金丝 |

---

## 2. 程序启动后先做什么

代码入口是 `setup()`：

```cpp
void setup() {
    Serial.begin(DEBUG_BAUD);
    CH_Pwr_Ctrller_Init(PCA9535ADDR);
    RS485_Bus_Init();
    pinMode(RUN_LED_IO, OUTPUT);
    pinMode(PWRUP_IO, OUTPUT);
    ChannelADCInit();
    CMDGET.attach_ms(100, SerialCMDGet);
    LEDTIMER.attach_ms(500, LED_Toggle);
}
```

通俗理解：

1. 打开 USB 调试串口。
2. 初始化通道电源控制芯片。
3. 初始化 RS485 通信。
4. 设置运行灯 `RUN_LED`。
5. 设置总电源开关 `PWRUP_IO`。
6. 初始化 ADS1115。
7. 每 100 ms 检查一次电脑有没有发命令。
8. 每 500 ms 闪一次运行灯。

---

## 3. 命令怎么控制合金丝

代码支持这些命令：

| 命令 | 含义 |
|---|---|
| `CH1 100` | CH1 通电 100 ms |
| `CH2 200` | CH2 通电 200 ms |
| `DUALCH 100` | CH1 和 CH2 同时通电 100 ms |
| `RST` | 重启 ESP32 |

命令由两个入口进入：

| 入口 | 函数 |
|---|---|
| USB 串口 | `SerialCMDGet()` |
| RS485 | `RS485CMDHandle()` |

两者逻辑基本一样。

---

## 4. 加热动作的真实流程

以 `CH1 100` 为例：

```mermaid
flowchart TD
    A["电脑发送 CH1 100"] --> B["ESP32读取命令 SerialCMDGet"]
    B --> C["BusPowerUp 打开总电源"]
    C --> D["PWRUP_IO 变 HIGH"]
    D --> E["Q2高边开关导通，VCC2上电"]
    E --> F["ADCREAD定时采样 CH1"]
    F --> G["100 ms后 POWERTICKER触发 BusPowerDown"]
    G --> H["PWRUP_IO 变 LOW，总电源关闭"]
```

注意：这份代码本身主要控制的是**总电源开关**和**采样**。  
你后来新增的左右独立 NMOS PWM：`SMA_L_PWM / SMA_R_PWM`，需要在代码里继续加 PWM 控制逻辑，才能实现左右丝不同 PWM。

---

## 5. 电流是怎么测出来的

硬件路径：

```text
SMA电流 → R_SENSE 采样电阻 → AD8226放大 → ADS1115采样 → ESP32计算电流
```

代码里是：

```cpp
currCH2 = ChannelADCActVolGet(0X00) * 1000 / currentGain - biasCurr[1];
currCH1 = ChannelADCActVolGet(0X03) * 1000 / currentGain - biasCurr[0];
```

对应关系：

| ADS1115通道 | 代码 | 含义 |
|---|---|---|
| CH0 | `0X00` | 电流通道 2 |
| CH3 | `0X03` | 电流通道 1 |
| CH2 | `0X02` | 总线电压 `VCC2` |

`currentGain = 5.04` 的意思是：  
ADC 读到的电压经过换算后变成 mA 电流。

---

## 6. 总线电压怎么测

代码：

```cpp
busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;
```

硬件上 `VCC2` 不是直接进 ADS1115，而是先经过电阻分压。

所以代码里乘以 `16`，是在把分压后的电压还原成真实总线电压。

---

## 7. 超流保护怎么工作

代码：

```cpp
void OverCurrentHandle(float dat){
    if(dat > protectCurr){
        BusPowerDown();
        Serial.println("ERR: over current protect");
    }
}
```

含义：

- `protectCurr = 550`
- 如果任意一路电流超过 550 mA
- 立刻调用 `BusPowerDown()`
- 关闭总电源

这对 SMA 很重要，因为 76 μm SMA 丝很细，过流容易烧断。

---

## 8. RS485 是怎么参与工作的

RS485 初始化：

```cpp
HardwareSerial rs485serial(1);

void RS485_Bus_Init(void){
    rs485serial.begin(DEBUG_BAUD);
    rs485serial.setPins(RS485_RXD_IO, RS485_TXD_IO, -1, RS485_RDEN_IO);
    rs485serial.setMode(UART_MODE_RS485_HALF_DUPLEX);
    rs485serial.onReceive(RS485CMDHandle);
}
```

通俗理解：

- `RS485_RXD_IO`：ESP32 接收 RS485 数据
- `RS485_TXD_IO`：ESP32 发送 RS485 数据
- `RS485_RDEN_IO`：控制 RS485 收发方向
- `UART_MODE_RS485_HALF_DUPLEX`：半双工 RS485，收发共用一对 A/B 线

U9 的作用就是把 ESP32 的普通串口信号转换成 `RS485_P / RS485_N` 差分信号。

---

## 9. 这份代码目前还缺什么

结合你现在的新板子，后面代码需要新增这些内容：

### 9.1 左右 SMA 独立 PWM

你硬件已经加了：

| 信号 | ESP32引脚 | 控制 |
|---|---|---|
| `SMA_L_PWM` | IO25 | 左 SMA NMOS |
| `SMA_R_PWM` | IO26 | 右 SMA NMOS |

后续代码要加：

- `ledcSetup()`
- `ledcAttachPin()`
- `ledcWrite()`

这样才能给左右 SMA 不同 PWM 占空比。

### 9.2 磁栅尺读数

你硬件已经加了：

| 信号 | ESP32引脚 |
|---|---|
| `MSR_A` | IO32 |
| `MSR_B` | IO33 |
| `MSR_Z` | IO34 |

后续代码要加：

- A/B 正交编码计数
- Z 相归零
- 位移换算成 mm
- 和电流、电压一起记录

### 9.3 闭环控制

目前代码是：

```text
通电固定时间 → 采样 → 到时间关断
```

后续论文实验需要升级为：

```text
目标位移 → 读取磁栅尺位移 → 计算误差 → 调整左右PWM → 滑块到目标位置
```

---

## 10. 代码和实验系统的最终目标

你最终要实现的是：

```mermaid
flowchart LR
    A["目标位移 x_ref"] --> B["控制器/PINN模型"]
    B --> C["输出左PWM / 右PWM"]
    C --> D["Q3/Q4驱动左右SMA"]
    D --> E["滑块运动"]
    E --> F["磁栅尺测位移"]
    E --> G["ADS1115测电流和电压"]
    F --> B
    G --> B
```

也就是：

- SMA 是执行器
- 磁栅尺是位移反馈
- ADS1115 是电流/电压反馈
- ESP32 是底层控制器
- PINN/物理启发网络是上层模型

---

## 11. 你现在最应该先做的代码修改顺序

1. 先不改复杂控制，只保证原代码能烧录、能读 ADC。
2. 加入 `SMA_L_PWM / SMA_R_PWM` 两路 PWM 输出。
3. 用低占空比测试单根 SMA 是否能加热。
4. 加入磁栅尺 A/B/Z 读取。
5. 同步打印：时间、电流1、电流2、总线电压、位移。
6. 做阶跃实验，采集训练 PINN 的数据。
7. 再做闭环控制。

---

## 12. 一句话总结

这份代码现在是一个“定时通电 + 电流电压采样 + 超流保护”的基础程序。  
你现在的新硬件已经具备双丝拮抗控制能力，但代码还需要继续加入：

- 左右独立 PWM
- 磁栅尺位移读取
- 数据记录
- 位移闭环控制
- 后续 PINN 模型接口

