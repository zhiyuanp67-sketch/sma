# SMA 双丝驱动代码逐行硬件原理说明（新手版）

本文档用于帮助你从零理解这段 ESP32 程序是怎么工作的，以及它如何调用你电路板上的硬件。  
这份代码来自单根/双通道 SMA 加热采集板的基础程序，核心功能是：

1. 接收 USB 串口或 RS485 命令。
2. 打开 SMA 加热总电源。
3. 按命令给 CH1、CH2 或双通道通电一段时间。
4. 用 ADS1115 读取电流和总线电压。
5. 如果电流过大，自动关断电源保护 SMA。
6. 通过串口和 RS485 打印采样结果。

---

## 1. 代码对应的硬件总体结构

整块板可以理解成这几部分：

| 模块 | 硬件 | 代码里对应 | 作用 |
|---|---|---|---|
| 主控 | ESP32-PICO-D4 | `setup()`、`loop()`、各类函数 | 控制整块板 |
| USB调试 | ESP32 USB串口 | `Serial` | 电脑直接发命令、看数据 |
| RS485通信 | U9 RS485收发器 | `rs485serial` | 外部控制器远距离通信 |
| 总电源开关 | Q2高边MOS + U15三极管 | `PWRUP_IO` | 控制 SMA 加热电源 VCC2 开关 |
| ADC采样 | ADS1115 U6 | `ChannelADCActVolGet()` | 读取电压量 |
| 电流放大 | AD8226 U13/U14 | 硬件完成 | 放大采样电阻上的小电压 |
| 电流采样 | R_SENSE_L/R | `currCH1/currCH2` | 通过压降计算电流 |
| 运行灯 | LED | `RUN_LED_IO`、`LED_Toggle()` | 显示程序是否在运行 |

---

## 2. 程序一开始包含了哪些库

```cpp
#include <Arduino.h>
#include <Ticker.h>
#include "ADCsamp.h"
#include "driver/uart.h"
#include "Marcos.h"
#include "CHPwrCtrller.h"
```

### 2.1 `Arduino.h`

这是 Arduino/PlatformIO 程序的基础库。

它提供：

- `setup()`
- `loop()`
- `pinMode()`
- `digitalWrite()`
- `delay()`
- `Serial`

简单说：没有它，ESP32 的基本 Arduino 函数不能用。

### 2.2 `Ticker.h`

这是定时器库。

代码里用它实现：

- 每 100 ms 检查一次串口命令。
- 每隔固定时间读取 ADC。
- 到设定时间后自动关闭电源。
- 每 500 ms 闪烁一次运行灯。

它的特点是：不需要你在 `loop()` 里一直写 `delay()`，定时器会自动调用函数。

### 2.3 `ADCsamp.h`

这是你们自己写的 ADS1115 采样相关代码。

里面大概率包含：

- ADS1115 初始化函数 `ChannelADCInit()`
- ADS1115 读取函数 `ChannelADCActVolGet()`

硬件上对应 U6 ADS1115。

### 2.4 `driver/uart.h`

这是 ESP32 底层 UART 驱动库。

代码里主要用于 RS485 半双工模式：

```cpp
rs485serial.setMode(UART_MODE_RS485_HALF_DUPLEX);
```

### 2.5 `Marcos.h`

这个文件一般放各种宏定义。

比如：

- `DEBUG_BAUD`
- `RUN_LED_IO`
- `PWRUP_IO`
- `RS485_RXD_IO`
- `RS485_TXD_IO`
- `RS485_RDEN_IO`
- `ADCFREQ`
- `RS485_TIMEOUT`

这些名字最终都对应 ESP32 的具体引脚或参数。

### 2.6 `CHPwrCtrller.h`

这是通道电源控制相关代码。

里面有：

```cpp
CH_Pwr_Ctrller_Init(PCA9535ADDR);
CH_Pwr_Up(i);
CH_Pwr_Down(i);
```

从命名看，它可能通过 PCA9535 这类 IO 扩展芯片控制多路电源开关。

---

## 3. 全局变量是什么意思

### 3.1 ADC原始电压数组

```cpp
float rawVolts[4];
```

这是一个长度为 4 的浮点数组。

原因是 ADS1115 有 4 个输入通道：

- AIN0
- AIN1
- AIN2
- AIN3

这个变量在当前代码里没有明显使用，可能是之前预留的。

### 3.2 电流偏置

```cpp
float biasCurr[2] = {0.2, 0};
```

意思是电流采集存在零点误差。

比如没有电流时，ADC 可能不显示 0 mA，而显示 0.2 mA。

所以代码后面会减去这个偏置：

```cpp
currCH1 = ... - biasCurr[0];
currCH2 = ... - biasCurr[1];
```

硬件原因：

- AD8226 输入失调
- ADS1115 零点偏差
- 采样电阻和布线引入误差

### 3.3 总线电压偏置

```cpp
float biasBusVol = 0;
```

用于修正总线电压采样误差。

例如真实电压是 12.00 V，但采样算出来是 12.08 V，可以把 `biasBusVol` 调成 `0.08`。

### 3.4 实时采样结果

```cpp
float busVoltage;
float currCH1, currCH2;
```

分别表示：

- `busVoltage`：SMA 加热总线电压，也就是 VCC2。
- `currCH1`：通道 1 电流。
- `currCH2`：通道 2 电流。

### 3.5 过流保护阈值

```cpp
float protectCurr = 550;
```

单位是 mA。

如果采样到电流超过 550 mA，就立即断电。

对 76 μm SMA 丝来说，这个保护很重要。因为 SMA 丝很细，过流可能直接烧断。

### 3.6 电流换算增益

```cpp
float currentGain = 5.04;
```

它用于把 ADS1115 读到的电压换算成电流。

代码里：

```cpp
currCH1 = ChannelADCActVolGet(0X03) * 1000 / currentGain - biasCurr[0];
```

可以理解为：

```text
ADC电压 → 乘1000变成 mV → 除以 currentGain → 得到 mA
```

这个值来自硬件：

- R_SENSE = 0.1Ω
- AD8226 放大倍数约 50.4

电流产生采样电阻压降：

```text
V_sense = I × 0.1Ω
```

AD8226 放大后：

```text
V_adc = V_sense × 50.4
```

所以最后需要通过比例换算回电流。

### 3.7 采样计数

```cpp
uint16_t sampcnt = 0;
```

每采样一次就加 1。

打印时会显示：

```text
@ cnt: xxx
```

这个可以用来知道一次加热过程中采样了多少个点。

---

## 4. 串口和定时器对象

### 4.1 RS485串口

```cpp
HardwareSerial rs485serial(1);
```

ESP32 有多个硬件串口。

这里创建了 `Serial1`，专门给 RS485 使用。

普通 USB 调试串口是：

```cpp
Serial
```

RS485 串口是：

```cpp
rs485serial
```

硬件对应：

- ESP32 TXD → U9 DI
- ESP32 RXD ← U9 RO
- ESP32 DIR → U9 DE/RE#
- U9 A/B → RS485_P / RS485_N

### 4.2 四个 Ticker 定时器

```cpp
Ticker POWERTICKER;
Ticker CMDGET;
Ticker ADCREAD;
Ticker LEDTIMER;
```

它们分别负责：

| 定时器 | 作用 |
|---|---|
| `POWERTICKER` | 到时间后关闭加热电源 |
| `CMDGET` | 周期性检查 USB 串口命令 |
| `ADCREAD` | 周期性读取 ADC |
| `LEDTIMER` | 周期性闪烁运行灯 |

---

## 5. 函数声明区

```cpp
void SerialCMDGet(void);
void EdgeDetect(uint16_t* inout, uint16_t min, uint16_t max);
void ADCread();
void BusPowerUp();
void BusPowerDown();
void ADCreadCH1();
void ADCreadCH2();
void printCMDHint();
void OverCurrentHandle(float dat);
void RS485_Bus_Init(void);
void RS485CMDHandle();
void LED_Toggle();
```

这是告诉编译器：后面会定义这些函数。

因为 C++ 编译时需要提前知道函数名字。

---

## 6. `setup()`：系统上电初始化

```cpp
void setup() {
    Serial.begin(DEBUG_BAUD);
    delay(10);
    CH_Pwr_Ctrller_Init(PCA9535ADDR);
    RS485_Bus_Init();
    Serial.println("Info: System Init.");
    rs485serial.println("Info: System Init.");
```

### 6.1 打开 USB 调试串口

```cpp
Serial.begin(DEBUG_BAUD);
```

这让 ESP32 可以通过 USB 和电脑通信。

`DEBUG_BAUD` 一般是 115200。

### 6.2 初始化通道电源控制器

```cpp
CH_Pwr_Ctrller_Init(PCA9535ADDR);
```

这一步初始化外部 IO 扩展芯片或通道控制器。

如果师兄板子上有 PCA9535，它用于控制多路开关。

### 6.3 初始化 RS485

```cpp
RS485_Bus_Init();
```

这一步会设置 RS485 串口引脚、波特率、半双工模式。

### 6.4 打印系统启动信息

```cpp
Serial.println("Info: System Init.");
rs485serial.println("Info: System Init.");
```

同时通过 USB 串口和 RS485 打印。

---

## 7. 初始化运行灯和总电源控制引脚

```cpp
pinMode(RUN_LED_IO, OUTPUT);
digitalWrite(RUN_LED_IO, HIGH);
```

`RUN_LED_IO` 是运行灯引脚。

设置成输出后，先写 HIGH。

具体 HIGH 是亮还是灭，取决于 LED 是接 VCC 还是接 GND。  
从代码看，后面 `BusPowerUp()` 会写 LOW，可能 LOW 是亮。

```cpp
pinMode(PWRUP_IO, OUTPUT);
digitalWrite(PWRUP_IO, LOW);
```

`PWRUP_IO` 是加热总电源控制脚。

LOW 表示默认关闭 SMA 加热电源。

硬件上它控制 Q2/U15：

```text
ESP32 PWRUP_IO → U15三极管 → Q2高边MOS → VCC2
```

---

## 8. 初始化 ADC 和定时任务

```cpp
ChannelADCInit();
CMDGET.attach_ms(100, SerialCMDGet);
LEDTIMER.attach_ms(500, LED_Toggle);
printCMDHint();
```

### 8.1 初始化 ADS1115

```cpp
ChannelADCInit();
```

对应 U6 ADS1115。

这一步通常会：

- 初始化 I2C。
- 配置 ADS1115 地址。
- 设置采样速率。
- 设置输入量程。

### 8.2 每100ms检查一次USB串口命令

```cpp
CMDGET.attach_ms(100, SerialCMDGet);
```

意思是：每隔 100 ms 自动调用一次：

```cpp
SerialCMDGet()
```

### 8.3 每500ms闪一次LED

```cpp
LEDTIMER.attach_ms(500, LED_Toggle);
```

每 500 ms 调一次：

```cpp
LED_Toggle()
```

### 8.4 打印命令提示

```cpp
printCMDHint();
```

告诉使用者可以输入：

- `CH1 100`
- `CH2 200`
- `DUALCH 100`
- `RST`

---

## 9. `loop()` 为什么是空的

```cpp
void loop() {
}
```

这段程序主要靠 Ticker 定时器工作，所以 `loop()` 里不需要一直写逻辑。

实际后台在运行：

- `CMDGET` 定时检查命令。
- `ADCREAD` 定时读取 ADC。
- `LEDTIMER` 定时闪灯。
- `POWERTICKER` 到时间关电源。

这是一种事件驱动结构。

---

## 10. `SerialCMDGet()`：USB串口命令处理

这个函数是电脑通过 USB 串口控制板子的入口。

```cpp
void SerialCMDGet(void){
    if(Serial.available() > 0){
```

如果电脑发来了数据，就进入处理。

```cpp
CMDGET.detach();
```

先暂停命令检测定时器，避免函数执行过程中又重复进入。

```cpp
delay(50);
```

等 50 ms，让串口数据接收完整。

```cpp
String SerCmd = Serial.readStringUntil(' ');
uint16_t chargeTime = Serial.parseInt();
```

例如你输入：

```text
CH1 100
```

那么：

- `SerCmd = "CH1"`
- `chargeTime = 100`

```cpp
while(Serial.read() > 0);
```

清空剩余串口缓存。

```cpp
EdgeDetect(&chargeTime, 5, 60000);
```

限制通电时间：

- 最小 5 ms
- 最大 60000 ms

防止误输入太小或太大。

---

## 11. CH1命令如何执行

```cpp
if(!SerCmd.compareTo("CH1")){
    Serial.println("***System operation, power up CH1 at " + String(chargeTime) + " mS.***");
    BusPowerUp();
    ADCREAD.attach_ms((1000 / ADCFREQ), ADCreadCH1);
    delay(10);
    POWERTICKER.once_ms(chargeTime, BusPowerDown);
}
```

执行顺序：

1. 判断命令是不是 `CH1`。
2. 打印提示。
3. 调用 `BusPowerUp()` 打开加热总电源。
4. 启动 ADC 定时采样，调用 `ADCreadCH1()`。
5. 延迟 10 ms。
6. 设置一个一次性定时器，到 `chargeTime` 后调用 `BusPowerDown()`。

硬件实际动作：

```text
ESP32 PWRUP_IO 拉高
→ Q2高边MOS导通
→ VCC2上电
→ SMA通道有加热电源
→ ADS1115持续采样CH1电流和总线电压
→ 到时间自动断电
```

---

## 12. CH2命令如何执行

```cpp
if(!SerCmd.compareTo("CH2")){
    Serial.println("***System operation, power up CH2 at " + String(chargeTime) + " mS.***");
    BusPowerUp();
    ADCREAD.attach_ms((1000 / ADCFREQ), ADCreadCH2);
    delay(10);
    POWERTICKER.once_ms(chargeTime, BusPowerDown);
}
```

逻辑和 CH1 一样，只是采样函数变成：

```cpp
ADCreadCH2()
```

也就是只打印 CH2 电流和总线电压。

---

## 13. DUALCH命令如何执行

```cpp
if(!SerCmd.compareTo("DUALCH")){
    Serial.println("***System operation, power up CH1 and CH2 at " + String(chargeTime) + " mS.***");
    BusPowerUp();
    ADCREAD.attach_ms((1000 / ADCFREQ), ADCread);
    delay(10);
    POWERTICKER.once_ms(chargeTime, BusPowerDown);
}
```

`DUALCH` 会同时采样两路：

```cpp
ADCread()
```

它会读：

- CH1 电流
- CH2 电流
- 总线电压

注意：原始代码这里仍然主要是打开总电源。  
如果你的新板子要让左右 SMA 真正独立控制，还要在这里加入左右 PWM 控制。

---

## 14. RST命令

```cpp
if(!SerCmd.compareTo("RST")){
    Serial.println("The system will be restart in one second.");
    delay(1100);
    ESP.restart();
}
```

输入 `RST` 后，ESP32 延迟约 1 秒重启。

---

## 15. 恢复串口命令检测

```cpp
CMDGET.attach_ms(100, SerialCMDGet);
```

命令处理完之后，再次启动定时器，让系统继续监听下一条命令。

---

## 16. `EdgeDetect()`：限制通电时间

```cpp
void EdgeDetect(uint16_t* inout, uint16_t min, uint16_t max){
    if(*inout < min)
        *inout = min;
    else if(*inout > max){
        *inout = max;
    }
}
```

这个函数的作用是防止输入时间越界。

例如：

- 输入 `CH1 1`，会自动改成 5 ms。
- 输入 `CH1 999999`，会自动改成 60000 ms。

为什么需要它：

SMA 是热驱动器，通电时间太长会过热，甚至烧断。

---

## 17. `ADCread()`：双通道采样

```cpp
void ADCread(){
    sampcnt++;
```

采样计数加 1。

```cpp
currCH2 = ChannelADCActVolGet(0X00) * 1000 / currentGain - biasCurr[1];
```

读取 ADS1115 的 CH0。

代码注释写明：

```text
ADC channel 0 converts current channel 2
```

所以：

- ADS1115 CH0 → 电流通道 2

```cpp
OverCurrentHandle(currCH2);
```

检查 CH2 是否过流。

```cpp
busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;
```

读取 ADS1115 CH2，用于总线电压。

为什么乘 16：

硬件上 VCC2 经过电阻分压后再进 ADC。  
ADC 读到的是缩小后的电压，所以代码乘 16 还原。

```cpp
currCH1 = ChannelADCActVolGet(0X03) * 1000 / currentGain - biasCurr[0];
```

读取 ADS1115 CH3。

注释写明：

```text
ADC channel 3 converts current channel 1
```

所以：

- ADS1115 CH3 → 电流通道 1

```cpp
OverCurrentHandle(currCH1);
```

检查 CH1 是否过流。

最后打印：

```cpp
Serial.println("CH1:" + String(currCH1) + "mA, CH2:" + String(currCH2) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
rs485serial.println(...);
```

同一份数据同时发到：

- USB 串口
- RS485

---

## 18. 电流采样的硬件原理

以 CH1 为例：

```text
SMA电流流过 R_SENSE_L
→ R_SENSE_L 两端出现很小电压
→ AD8226 U13 放大这个电压
→ 输出到 ADS1115 CH3
→ ESP32 读取 CH3
→ 换算成 mA
```

为什么要 AD8226：

R_SENSE 只有 0.1Ω。

如果电流是 100 mA：

```text
V = I × R = 0.1A × 0.1Ω = 0.01V = 10mV
```

10 mV 太小，直接测不准，所以要放大约 50 倍，变成约 0.5 V。

---

## 19. `ADCreadCH1()`：只采 CH1

```cpp
void ADCreadCH1(){
    sampcnt++;
    busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;
    currCH1 = ChannelADCActVolGet(0X03) * 1000 / currentGain - biasCurr[0];
    OverCurrentHandle(currCH1);
    Serial.println(...);
    rs485serial.println(...);
}
```

它只读取：

- 总线电压 CH2
- CH1 电流 CH3

适合只加热 CH1 的时候使用。

---

## 20. `ADCreadCH2()`：只采 CH2

```cpp
void ADCreadCH2(){
    sampcnt++;
    currCH2 = ChannelADCActVolGet(0X00) * 1000 / currentGain - biasCurr[1];
    OverCurrentHandle(currCH2);
    busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;
    Serial.println(...);
    rs485serial.println(...);
}
```

它只读取：

- CH2 电流 CH0
- 总线电压 CH2

适合只加热 CH2 的时候使用。

---

## 21. `BusPowerUp()`：打开加热电源

```cpp
void BusPowerUp(){
    sampcnt = 0;
    digitalWrite(RUN_LED_IO, LOW);
    digitalWrite(PWRUP_IO, HIGH);
}
```

步骤：

1. 采样计数清零。
2. 改变运行灯状态。
3. `PWRUP_IO` 拉高。

硬件结果：

```text
PWRUP_IO HIGH
→ U15三极管状态改变
→ Q2高边MOS导通
→ VCC2有电
→ SMA加热通道获得电源
```

这里打开的是总电源，不是单独某一根 SMA 的 PWM。

---

## 22. `BusPowerDown()`：关闭加热电源

```cpp
void BusPowerDown(){
    digitalWrite(RUN_LED_IO, HIGH);
    digitalWrite(PWRUP_IO, LOW);
    delay(10);
    ADCREAD.detach();
    printCMDHint();
}
```

步骤：

1. 改变运行灯状态。
2. `PWRUP_IO` 拉低。
3. 等 10 ms。
4. 停止 ADC 定时采样。
5. 再次打印命令提示。

硬件结果：

```text
PWRUP_IO LOW
→ Q2关闭
→ VCC2断电
→ SMA停止加热
```

---

## 23. `printCMDHint()`：打印提示信息

这个函数没有直接控制硬件，只是告诉你怎么用。

它通过两个通道打印：

```cpp
Serial.println(...)
rs485serial.println(...)
```

所以你无论用 USB 还是 RS485，都能看到提示。

---

## 24. `OverCurrentHandle()`：过流保护

```cpp
void OverCurrentHandle(float dat){
    if(dat > protectCurr){
        BusPowerDown();
        Serial.println("ERR: over current protect");
        rs485serial.println("ERR: over current protect");
    }
}
```

如果当前电流超过 `protectCurr = 550 mA`：

1. 立即调用 `BusPowerDown()`。
2. 关闭 SMA 加热总电源。
3. 通过 USB 和 RS485 打印错误。

为什么重要：

SMA 丝直径只有 76 μm，很容易因为过流过热损坏。  
这是最基础的安全保护。

---

## 25. `RS485_Bus_Init()`：初始化RS485

```cpp
void RS485_Bus_Init(void){
    rs485serial.begin(DEBUG_BAUD);
```

打开 Serial1。

```cpp
rs485serial.setPins(RS485_RXD_IO, RS485_TXD_IO, -1, RS485_RDEN_IO);
```

设置 RS485 使用的 ESP32 引脚：

- RXD：接 U9 的 RO
- TXD：接 U9 的 DI
- 没有 CTS，所以是 `-1`
- `RS485_RDEN_IO`：控制收发方向，接 U9 的 DE/RE#

```cpp
rs485serial.setHwFlowCtrlMode(UART_HW_FLOWCTRL_DISABLE, 64);
```

关闭硬件流控。

```cpp
rs485serial.setMode(UART_MODE_RS485_HALF_DUPLEX);
```

设置为 RS485 半双工。

半双工意思是：

```text
同一对 A/B 线，某一时刻只能发或收，不能同时发收。
```

```cpp
rs485serial.setTimeout(RS485_TIMEOUT);
```

设置读取超时时间。

```cpp
rs485serial.onReceive(RS485CMDHandle);
```

当 RS485 收到数据时，自动调用：

```cpp
RS485CMDHandle()
```

---

## 26. `RS485CMDHandle()`：RS485命令处理

这个函数和 `SerialCMDGet()` 很像，只是输入来源从 USB 变成 RS485。

例如上位机通过 RS485 发：

```text
CH1 100
```

程序也会执行：

1. 打开总电源。
2. 开始 ADC 采样。
3. 到时间后关闭电源。

区别是：

- USB 入口用 `Serial`
- RS485 入口用 `rs485serial`

---

## 27. `LED_Toggle()`：运行灯翻转

```cpp
void LED_Toggle(){
    digitalWrite(RUN_LED_IO, !digitalRead(RUN_LED_IO));
}
```

每 500 ms 执行一次。

它会读取当前 LED 状态，然后取反。

所以 LED 会闪烁。

这说明程序还活着。

---

## 28. 当前代码与新硬件的关系

你现在的新硬件相比师兄原板，增加/明确了：

- 左 SMA 独立 NMOS：`SMA_L_PWM`
- 右 SMA 独立 NMOS：`SMA_R_PWM`
- 磁栅尺接口：`MSR_A / MSR_B / MSR_Z`
- 拮抗式 SMA 结构

但是这份代码里还没有真正使用：

- `SMA_L_PWM`
- `SMA_R_PWM`
- `MSR_A`
- `MSR_B`
- `MSR_Z`

所以当前代码仍然是基础版。

---

## 29. 为什么现在代码还不能完整实现拮抗控制

拮抗式 SMA 控制需要：

```text
左丝加热多少
右丝加热多少
滑块当前位置是多少
目标位置是多少
误差是多少
下一步 PWM 怎么调
```

而当前代码主要是：

```text
收到命令
打开总电源
采样电流电压
到时间关电
```

它缺少：

1. 左右两路 PWM 输出。
2. 磁栅尺位移读取。
3. 位置闭环控制。
4. 数据记录格式。
5. 和 PINN 模型的数据接口。

---

## 30. 后续代码应该怎么升级

### 第一步：加入左右 PWM 初始化

需要在 `setup()` 中加入类似：

```cpp
ledcSetup(0, 1000, 10);
ledcSetup(1, 1000, 10);
ledcAttachPin(SMA_L_PWM_IO, 0);
ledcAttachPin(SMA_R_PWM_IO, 1);
```

含义：

- 通道 0 控制左 SMA。
- 通道 1 控制右 SMA。
- PWM 频率 1000 Hz。
- 分辨率 10 bit，占空比范围 0 到 1023。

### 第二步：加左右占空比输出

```cpp
ledcWrite(0, dutyL);
ledcWrite(1, dutyR);
```

其中：

- `dutyL` 控制左丝加热强度。
- `dutyR` 控制右丝加热强度。

### 第三步：加入磁栅尺读取

磁栅尺 A/B 相用于判断位移和方向：

```text
A/B 正交信号 → ESP32中断计数 → 得到位移脉冲数 → 换算成 mm
```

Z 相用于零点校准。

### 第四步：实现闭环控制

最终控制逻辑应该是：

```text
目标位移 x_ref
读取当前位移 x
误差 e = x_ref - x
根据误差计算 dutyL/dutyR
输出 PWM
循环更新
```

---

## 31. 整体调用关系图

```text
setup()
 ├─ Serial.begin()
 ├─ CH_Pwr_Ctrller_Init()
 ├─ RS485_Bus_Init()
 ├─ ChannelADCInit()
 ├─ CMDGET定时调用 SerialCMDGet()
 └─ LEDTIMER定时调用 LED_Toggle()

SerialCMDGet() / RS485CMDHandle()
 ├─ 解析 CH1/CH2/DUALCH/RST
 ├─ BusPowerUp()
 ├─ ADCREAD定时调用 ADCreadCH1/CH2/ADCread
 └─ POWERTICKER到时间调用 BusPowerDown()

ADCread()
 ├─ ChannelADCActVolGet(CH0) → CH2电流
 ├─ ChannelADCActVolGet(CH2) → 总线电压
 ├─ ChannelADCActVolGet(CH3) → CH1电流
 ├─ OverCurrentHandle()
 └─ Serial/RS485打印数据
```

---

## 32. 一句话总结

这份代码现在做的是：

> 用 ESP32 接收命令，打开 SMA 加热总电源，用 ADS1115 + AD8226 采集电流和电压，并在过流或到时间后自动关断。

对于你的拮抗式 SMA 平台，它是很好的底层基础，但下一步必须补：

- 左右独立 PWM 控制。
- 磁栅尺位移读取。
- 数据同步采集。
- 位移闭环控制。
- PINN/物理启发模型接口。

