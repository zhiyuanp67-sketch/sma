from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


OUT = Path(r"C:\Users\21132\Documents\AGENTS。md\docs\SMA双丝驱动完整代码逐行注释硬件调用版.docx")


CODE = r'''#include <Arduino.h>
#include <Ticker.h>
#include "ADCsamp.h"
#include "driver/uart.h"
#include "Marcos.h"
#include "CHPwrCtrller.h"



float rawVolts[4];
float biasCurr[2] = {0.2, 0}; //空载时电流有偏置，调整这里
float biasBusVol = 0; //电压采集有偏置，调整这里
float busVoltage;
float currCH1, currCH2;
float protectCurr = 550;
// float nullCH;
float currentGain = 5.04;
uint16_t sampcnt = 0;

HardwareSerial rs485serial(1); // RS485 applied to Serial1

Ticker POWERTICKER; //power up and down timer units:mS
Ticker CMDGET; //the power controller and sampling command get timer, units:mS
Ticker ADCREAD; //bus voltage and current sampling timer units:mS
Ticker LEDTIMER;    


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
void setup() {
    Serial.begin(DEBUG_BAUD);
    delay(10);
    CH_Pwr_Ctrller_Init(PCA9535ADDR);
    RS485_Bus_Init();
    Serial.println("Info: System Init.");
    rs485serial.println("Info: System Init.");
    //run led io init
    pinMode(RUN_LED_IO, OUTPUT);
    digitalWrite(RUN_LED_IO, HIGH);
    //power up io init
    pinMode(PWRUP_IO, OUTPUT);
    digitalWrite(PWRUP_IO, LOW);

    ChannelADCInit();
    CMDGET.attach_ms(100, SerialCMDGet);
    LEDTIMER.attach_ms(500, LED_Toggle);
    printCMDHint();


    
}

void loop() {
    
    // for (uint8_t i = 0; i < 12; ++i) {
    //     Serial.print("set port high: ");
    //     Serial.println(i);
    //     CH_Pwr_Up(i);
    //     delay(1);
    // }
    // delay(1000);
    // for (int8_t i = 11; i >= 0; --i) {
    //     Serial.print("set port low: ");
    //     Serial.println(i);
    //     CH_Pwr_Down(i);
    //     delay(1);
    // }
    // for (int8_t i = 11; i >= 0; --i) {
    //     delay(1000);
    //     Serial.print("waiting...");
    // }
    

}

/*Debug serial command modifies the system running status
    function name: SerialCMDGet
    input: NULL
    output: NULL    
*/
void SerialCMDGet(void){
    if(Serial.available() > 0){
        CMDGET.detach();
        delay(50);
        String SerCmd = Serial.readStringUntil(' ');
        uint16_t chargeTime = Serial.parseInt();
        while(Serial.read() > 0);
        EdgeDetect(&chargeTime, 5, 60000); //限制通电时间至5-60000毫秒之间
        
        if(!SerCmd.compareTo("CH1")){
            Serial.println("***System operation, power up CH1 at " + String(chargeTime) + " mS.***");
            BusPowerUp();
            ADCREAD.attach_ms((1000 / ADCFREQ), ADCreadCH1);
            delay(10);
            POWERTICKER.once_ms(chargeTime, BusPowerDown);
        }
        if(!SerCmd.compareTo("CH2")){
            Serial.println("***System operation, power up CH2 at " + String(chargeTime) + " mS.***");
            BusPowerUp();
            ADCREAD.attach_ms((1000 / ADCFREQ), ADCreadCH2);
            delay(10);
            POWERTICKER.once_ms(chargeTime, BusPowerDown);
        }
        if(!SerCmd.compareTo("DUALCH")){
            Serial.println("***System operation, power up CH1 and CH2 at " + String(chargeTime) + " mS.***");
            BusPowerUp();
            ADCREAD.attach_ms((1000 / ADCFREQ), ADCread);
            delay(10);
            POWERTICKER.once_ms(chargeTime, BusPowerDown);
        }
        if(!SerCmd.compareTo("RST")){
            Serial.println("The system will be restart in one second.");
            delay(1100);
            ESP.restart();
        }
        CMDGET.attach_ms(100, SerialCMDGet);
    }
}

/*limit the duration of power up  */
void EdgeDetect(uint16_t* inout, uint16_t min, uint16_t max){
    if(*inout < min)
        *inout = min;
    else if(*inout > max){
        *inout = max;
    }
}

/*obtain the dual channel bus voltage and the current */
void ADCread(){
    sampcnt++;
    currCH2 = ChannelADCActVolGet(0X00) * 1000 / currentGain - biasCurr[1];  //ADC channel 0 converts current channel 2
    OverCurrentHandle(currCH2);
    busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;  //busvoltage
    currCH1 = ChannelADCActVolGet(0X03) * 1000 / currentGain - biasCurr[0];    //ADC channel 3 converts current channel 1
    OverCurrentHandle(currCH1);
    Serial.println("CH1:" + String(currCH1) + "mA, CH2:" + String(currCH2) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
    rs485serial.println("CH1:" + String(currCH1) + "mA, CH2:" + String(currCH2) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
}

/*obtain the channel one bus voltage and the current */
void ADCreadCH1(){
    sampcnt++;
    busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;  //busvoltage
    currCH1 = ChannelADCActVolGet(0X03) * 1000 / currentGain - biasCurr[0];    //ADC channel 3 converts current channel 1
    OverCurrentHandle(currCH1);
    Serial.println("CH1:" + String(currCH1) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
    rs485serial.println("CH1:" + String(currCH1) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
}

/*obtain the channel two bus voltage and the current */
void ADCreadCH2(){
    sampcnt++;
    currCH2 = ChannelADCActVolGet(0X00) * 1000 / currentGain - biasCurr[1];  //ADC channel 0 converts current channel 2
    OverCurrentHandle(currCH2);
    busVoltage = ChannelADCActVolGet(0X02) * 16 - biasBusVol;  //busvoltage
    Serial.println("CH2:" + String(currCH2) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
    rs485serial.println("CH2:" + String(currCH2) + "mA, busvol:" + String(busVoltage) + "V. @ cnt:" + String(sampcnt));
}

/*power up the bus power*/
void BusPowerUp(){
    sampcnt = 0;
    digitalWrite(RUN_LED_IO, LOW);
    digitalWrite(PWRUP_IO, HIGH);
}
/*power up the bus power*/
void BusPowerDown(){
    digitalWrite(RUN_LED_IO, HIGH);
    digitalWrite(PWRUP_IO, LOW);
    delay(10);
    ADCREAD.detach();
    printCMDHint();
}

/*the command hints print out info, which is input via RS485 or debug port*/
void printCMDHint(){
    Serial.println("\nThe commands are listed below:");
    Serial.println("CH1,CH2 and DUALCH are three channels' keywords, followed by digits(mS).");
    Serial.println("--CH1 100 -- represents channel one power up 100mS.");
    Serial.println("--CH2 200 -- represents channel two power up 200mS.");
    Serial.println("--DUALCH 100 -- represents channel one and two power up 100mS.");
    Serial.println("The power up time gap for both channels ranges from 5 to 60000 mS.");
    Serial.println("Waiting for the next command... \n");
    //RS485
    rs485serial.println("\nThe commands are listed below:");
    rs485serial.println("CH1,CH2 and DUALCH are three channels' keywords, followed by digits(mS).");
    rs485serial.println("--CH1 100 -- represents channel one power up 100mS.");
    rs485serial.println("--CH2 200 -- represents channel two power up 200mS.");
    rs485serial.println("--DUALCH 100 -- represents channel one and two power up 100mS.");
    rs485serial.println("The power up time gap for both channels ranges from 5 to 60000 mS.");
    rs485serial.println("Waiting for the next command... \n");
}

/*over current protection function*/
void OverCurrentHandle(float dat){
    if(dat > protectCurr){
        BusPowerDown();
        Serial.println("ERR: over current protect");
        rs485serial.println("ERR: over current protect");
    }
        
}

/*RS485 Initialize
    input: NULL
    output: NULL    
*/
void RS485_Bus_Init(void){
    rs485serial.begin(DEBUG_BAUD);
    rs485serial.setPins(RS485_RXD_IO, RS485_TXD_IO, -1, RS485_RDEN_IO); //setPins() shall be called after begin() - nothing done
    rs485serial.setHwFlowCtrlMode(UART_HW_FLOWCTRL_DISABLE, 64);
    rs485serial.setMode(UART_MODE_RS485_HALF_DUPLEX); //auto transmitting
    rs485serial.setTimeout(RS485_TIMEOUT);
    rs485serial.onReceive(RS485CMDHandle);
}

/*RS485 serial command modifies the system running status
    function name: RS485CMDHandle
    input: NULL
    output: NULL    
*/
void RS485CMDHandle(){
    if(rs485serial.available() > 0){
        delay(50);
        String SerCmd = rs485serial.readStringUntil(' ');
        uint16_t chargeTime = rs485serial.parseInt();
        while(rs485serial.read() > 0);
        EdgeDetect(&chargeTime, 5, 60000); //限制通电时间至5-60000毫秒之间
        
        if(!SerCmd.compareTo("CH1")){
            rs485serial.println("***System operation, power up CH1 at " + String(chargeTime) + " mS.***");
            BusPowerUp();
            ADCREAD.attach_ms((1000 / ADCFREQ), ADCreadCH1);
            delay(10);
            POWERTICKER.once_ms(chargeTime, BusPowerDown);
        }
        if(!SerCmd.compareTo("CH2")){
            rs485serial.println("***System operation, power up CH2 at " + String(chargeTime) + " mS.***");
            BusPowerUp();
            ADCREAD.attach_ms((1000 / ADCFREQ), ADCreadCH2);
            delay(10);
            POWERTICKER.once_ms(chargeTime, BusPowerDown);
        }
        if(!SerCmd.compareTo("DUALCH")){
            rs485serial.println("***System operation, power up CH1 and CH2 at " + String(chargeTime) + " mS.***");
            BusPowerUp();
            ADCREAD.attach_ms((1000 / ADCFREQ), ADCread);
            delay(10);
            POWERTICKER.once_ms(chargeTime, BusPowerDown);
        }
        if(!SerCmd.compareTo("RST")){
            rs485serial.println("The system will be restart in one second.");
            delay(1100);
            ESP.restart();
        }
    }
}

void LED_Toggle(){
    digitalWrite(RUN_LED_IO, !digitalRead(RUN_LED_IO));
}'''


COMMON_EXPLAIN = {
    "#include <Arduino.h>": "引入 Arduino 核心库。它让 ESP32 可以使用 setup、loop、pinMode、digitalWrite、delay、Serial 等基础功能。",
    "#include <Ticker.h>": "引入软件定时器库。代码用它定时检查命令、定时采样 ADC、定时关闭电源、定时闪灯。",
    '#include "ADCsamp.h"': "引入你们自己写的 ADS1115 采样驱动。对应硬件是 U6 ADS1115，用 I2C 读电流、电压。",
    '#include "driver/uart.h"': "引入 ESP32 底层 UART 驱动。这里主要为了把 UART1 设置成 RS485 半双工模式。",
    '#include "Marcos.h"': "引入宏定义文件。这里面一般定义 DEBUG_BAUD、RUN_LED_IO、PWRUP_IO、RS485_RXD_IO 等引脚号和参数。",
    '#include "CHPwrCtrller.h"': "引入通道电源控制相关代码。原板可能通过 PCA9535 扩展 IO 控制多路通道。",
    "float rawVolts[4];": "定义 4 路原始电压数组。当前主程序没有直接用到，可能是早期调试或 ADC 采样库预留。",
    "float biasCurr[2] = {0.2, 0}; //空载时电流有偏置，调整这里": "两个电流通道的零点补偿。硬件没有电流时 AD8226/ADS1115 也可能读到一点偏置，所以用这里扣掉。",
    "float biasBusVol = 0; //电压采集有偏置，调整这里": "总线电压的零点补偿。如果电压采样有固定误差，可以在这里修正。",
    "float busVoltage;": "保存当前读到的母线电压，也就是 SMA 加热电源 VCC2/母线电压经过分压后换算出来的值。",
    "float currCH1, currCH2;": "保存两路 SMA 电流。CH1/CH2 对应两根合金丝的电流采样结果。",
    "float protectCurr = 550;": "过流保护阈值，单位按代码输出理解为 mA。电流超过约 550 mA 就自动关断总电源。",
    "// float nullCH;": "被注释掉的变量，没有参与编译。可能是以前预留的空通道。",
    "float currentGain = 5.04;": "电流换算系数。代码用 ADS1115 读到的电压乘 1000 再除以它，得到 mA。它和采样电阻、AD8226 增益有关。",
    "uint16_t sampcnt = 0;": "采样计数器。每采一次电流/电压加 1，用来观察当前是第几次采样。",
    "HardwareSerial rs485serial(1); // RS485 applied to Serial1": "创建 ESP32 的 UART1 串口对象，用它连接 U9 RS485 收发器。不是 USB 串口，是外部 485 总线。",
    "Ticker POWERTICKER; //power up and down timer units:mS": "定时关断 SMA 加热电源的定时器。比如 CH1 100，就是 100 ms 后自动调用 BusPowerDown。",
    "Ticker CMDGET; //the power controller and sampling command get timer, units:mS": "定时检查 USB 串口命令的定时器。每 100 ms 调一次 SerialCMDGet。",
    "Ticker ADCREAD; //bus voltage and current sampling timer units:mS": "定时采样电流、电压的定时器。加热期间按 ADCFREQ 周期反复读取 ADS1115。",
    "Ticker LEDTIMER;": "运行灯定时器。每 500 ms 调一次 LED_Toggle，让运行灯闪烁。",
}


def explain_line(line: str) -> str:
    s = line.strip()
    if not s:
        return "空行，用来分隔代码块，让程序更清楚。"
    if s in COMMON_EXPLAIN:
        return COMMON_EXPLAIN[s]
    if s.startswith("void ") and s.endswith(";"):
        return "函数声明，告诉编译器后面会有这个函数。这样 setup 或其他函数可以先调用它。"
    if s == "void setup() {":
        return "Arduino 程序上电后只执行一次的初始化入口。这里完成串口、RS485、IO、ADC、定时器初始化。"
    if s == "Serial.begin(DEBUG_BAUD);":
        return "打开 USB 调试串口。电脑串口助手通过它发送 CH1/CH2/DUALCH 命令，也能看到打印数据。DEBUG_BAUD 在 Marcos.h 里定义。"
    if s == "delay(10);":
        return "等待 10 ms，让刚启动的串口、电源或硬件状态稳定一点。"
    if s == "CH_Pwr_Ctrller_Init(PCA9535ADDR);":
        return "初始化 PCA9535 IO 扩展芯片。它用于原板多路通道电源控制；你的双丝版本如果不用 PCA9535，可以后续简化。"
    if s == "RS485_Bus_Init();":
        return "初始化 RS485 通信。对应硬件 U9，把 ESP32 UART1 接到 485A/485B 总线上。"
    if s.startswith('Serial.println("Info: System Init'):
        return "通过 USB 串口告诉电脑：系统初始化完成。"
    if s.startswith('rs485serial.println("Info: System Init'):
        return "通过 RS485 总线告诉外部控制器：系统初始化完成。"
    if s == "pinMode(RUN_LED_IO, OUTPUT);":
        return "把运行指示灯对应的 ESP32 IO 配置成输出。这个 IO 接到运行 LED。"
    if s == "digitalWrite(RUN_LED_IO, HIGH);":
        return "把运行灯 IO 拉高。根据 LED 接法不同，可能表示熄灭；后面 LED_Toggle 会让它闪烁。"
    if s == "pinMode(PWRUP_IO, OUTPUT);":
        return "把总电源开关控制脚配置成输出。这个 IO 通过 U15 三极管控制 Q2 高边 MOS，决定 SMA 加热母线是否上电。"
    if s == "digitalWrite(PWRUP_IO, LOW);":
        return "默认关闭 SMA 加热总电源。上电初始化时先保证合金丝不被误加热。"
    if s == "ChannelADCInit();":
        return "初始化 ADS1115。对应硬件 U6，ESP32 通过 I2C 与它通信，用来读电流和总线电压。"
    if s == "CMDGET.attach_ms(100, SerialCMDGet);":
        return "每 100 ms 自动调用一次 SerialCMDGet，检查电脑 USB 串口有没有新命令。"
    if s == "LEDTIMER.attach_ms(500, LED_Toggle);":
        return "每 500 ms 自动调用 LED_Toggle，让运行 LED 闪烁，表示程序还活着。"
    if s == "printCMDHint();":
        return "打印命令提示，告诉操作者可以输入 CH1 100、CH2 200、DUALCH 100 等命令。"
    if s == "void loop() {":
        return "Arduino 主循环。这个程序主要靠 Ticker 定时器和串口回调工作，所以 loop 基本为空。"
    if s.startswith("//"):
        return "注释掉的调试代码，不会执行。这里原来用于逐路测试通道开关。"
    if s == "void SerialCMDGet(void){":
        return "USB 串口命令处理函数。电脑通过 USB 发命令时，由它解析并启动加热/采样。"
    if s == "if(Serial.available() > 0){":
        return "判断 USB 串口是否收到数据。如果电脑没发命令，就什么也不做。"
    if s == "CMDGET.detach();":
        return "暂时关闭 100 ms 命令检查定时器，避免正在解析命令时又重复进入这个函数。"
    if s == "String SerCmd = Serial.readStringUntil(' ');":
        return "读取空格前面的命令字符串，例如 CH1、CH2、DUALCH、RST。"
    if s == "uint16_t chargeTime = Serial.parseInt();":
        return "读取命令后面的数字，作为加热时间，单位 ms。例如 CH1 100 中的 100。"
    if s == "while(Serial.read() > 0);":
        return "清空串口缓冲区剩余字符，避免影响下一次命令解析。"
    if s.startswith("EdgeDetect(&chargeTime"):
        return "限制加热时间范围，最短 5 ms，最长 60000 ms，防止误输入导致一直加热。"
    if s == 'if(!SerCmd.compareTo("CH1")){':
        return "如果命令是 CH1，就只启动通道 1 的采样和加热流程。"
    if s == 'if(!SerCmd.compareTo("CH2")){':
        return "如果命令是 CH2，就只启动通道 2 的采样和加热流程。"
    if s == 'if(!SerCmd.compareTo("DUALCH")){':
        return "如果命令是 DUALCH，就同时采集 CH1 和 CH2，适合双丝同时通电测试。"
    if s.startswith('Serial.println("***System operation'):
        return "通过 USB 串口打印当前执行的命令，方便你在电脑上确认系统真的收到命令。"
    if s.startswith('rs485serial.println("***System operation'):
        return "通过 RS485 打印当前执行的命令，方便外部控制器确认。"
    if s == "BusPowerUp();":
        return "打开 SMA 加热母线总电源。硬件路径是 ESP32 PWRUP_IO -> U15 -> Q2 -> VCC2。"
    if "ADCREAD.attach_ms" in s and "ADCreadCH1" in s:
        return "按设定采样频率反复调用 ADCreadCH1，只读取 CH1 电流和母线电压。"
    if "ADCREAD.attach_ms" in s and "ADCreadCH2" in s:
        return "按设定采样频率反复调用 ADCreadCH2，只读取 CH2 电流和母线电压。"
    if "ADCREAD.attach_ms" in s and "ADCread)" in s:
        return "按设定采样频率反复调用 ADCread，同时读取 CH1、CH2 和母线电压。"
    if s == "POWERTICKER.once_ms(chargeTime, BusPowerDown);":
        return "设置一次性定时器：到达 chargeTime 后自动调用 BusPowerDown 关断加热总电源。"
    if s == 'if(!SerCmd.compareTo("RST")){':
        return "如果命令是 RST，就准备重启 ESP32。"
    if s == "ESP.restart();":
        return "调用 ESP32 软件复位，相当于让控制器重新启动。"
    if s == "CMDGET.attach_ms(100, SerialCMDGet);":
        return "命令处理结束后，重新开启每 100 ms 检查 USB 串口命令。"
    if s == "void EdgeDetect(uint16_t* inout, uint16_t min, uint16_t max){":
        return "输入限幅函数。这里用指针直接修改 chargeTime，防止命令时间太小或太大。"
    if s == "if(*inout < min)":
        return "如果输入值小于最小值，就执行下一行把它改成最小值。"
    if s == "*inout = min;":
        return "把加热时间强制改成最小允许值。"
    if s == "else if(*inout > max){":
        return "如果输入值大于最大值，就进入这个分支。"
    if s == "*inout = max;":
        return "把加热时间强制改成最大允许值。"
    if s == "void ADCread(){":
        return "双通道采样函数。加热期间定时读取 CH1 电流、CH2 电流和母线电压。"
    if s == "sampcnt++;":
        return "采样次数加 1，方便串口输出时知道当前第几次采样。"
    if "currCH2 = ChannelADCActVolGet(0X00)" in s:
        return "从 ADS1115 的 AIN0 读取 CH2 电流放大后的电压，并换算成 mA。硬件对应 U14/右路电流采样。"
    if "busVoltage = ChannelADCActVolGet(0X02)" in s:
        return "从 ADS1115 的 AIN2 读取母线电压分压值，再乘 16 还原成实际加热母线电压。"
    if "currCH1 = ChannelADCActVolGet(0X03)" in s:
        return "从 ADS1115 的 AIN3 读取 CH1 电流放大后的电压，并换算成 mA。硬件对应 U13/左路电流采样。"
    if s.startswith("OverCurrentHandle(currCH"):
        return "把当前电流送入过流保护函数。如果超过 protectCurr，就立即关断总电源。"
    if s.startswith('Serial.println("CH'):
        return "通过 USB 串口输出采样结果，包括 CH1/CH2 电流、母线电压和采样次数。"
    if s.startswith('rs485serial.println("CH'):
        return "通过 RS485 输出同样的采样结果，给外部控制器或上位机读取。"
    if s == "void ADCreadCH1(){":
        return "单独读取 CH1 的采样函数。适合只给左侧/通道 1 SMA 加热时使用。"
    if s == "void ADCreadCH2(){":
        return "单独读取 CH2 的采样函数。适合只给右侧/通道 2 SMA 加热时使用。"
    if s == "void BusPowerUp(){":
        return "打开加热总电源函数。注意它控制的是总线 VCC2，不是单独 PWM 控制某根 SMA。"
    if s == "sampcnt = 0;":
        return "每次开始新一轮加热前，把采样计数清零。"
    if s == "digitalWrite(RUN_LED_IO, LOW);":
        return "加热开始时改变运行灯状态。具体亮/灭取决于 LED 是高电平亮还是低电平亮。"
    if s == "digitalWrite(PWRUP_IO, HIGH);":
        return "把总电源控制脚拉高，驱动 U15/Q2，让 SMA 加热母线 VCC2 上电。"
    if s == "void BusPowerDown(){":
        return "关闭加热总电源函数。到达设定时间或过流时都会调用它。"
    if s == "digitalWrite(PWRUP_IO, LOW);":
        return "把总电源控制脚拉低，关闭 Q2，切断 SMA 加热母线。"
    if s == "ADCREAD.detach();":
        return "停止 ADC 定时采样。电源已经关断，就不再继续定时读电流。"
    if s == "void printCMDHint(){":
        return "打印命令帮助信息。USB 和 RS485 两边都会打印。"
    if s.startswith('Serial.println("\\nThe commands'):
        return "通过 USB 串口打印命令列表开头。"
    if s.startswith('rs485serial.println("\\nThe commands'):
        return "通过 RS485 打印命令列表开头。"
    if s.startswith("Serial.println(") and "commands" in s:
        return "通过 USB 串口打印命令说明。"
    if s.startswith("rs485serial.println(") and "commands" in s:
        return "通过 RS485 打印命令说明。"
    if s == "void OverCurrentHandle(float dat){":
        return "过流保护函数。输入 dat 是当前电流值，单位按代码理解为 mA。"
    if s == "if(dat > protectCurr){":
        return "判断当前电流是否超过保护阈值 protectCurr。"
    if s.startswith('Serial.println("ERR: over current protect'):
        return "通过 USB 串口提示过流保护已经触发。"
    if s.startswith('rs485serial.println("ERR: over current protect'):
        return "通过 RS485 提示过流保护已经触发。"
    if s == "void RS485_Bus_Init(void){":
        return "RS485 初始化函数。配置 ESP32 UART1，并把它和 U9 RS485 芯片连接起来。"
    if s == "rs485serial.begin(DEBUG_BAUD);":
        return "以 DEBUG_BAUD 波特率启动 UART1。RS485 和 USB 调试使用相同波特率。"
    if s.startswith("rs485serial.setPins"):
        return "设置 UART1 的 RX、TX、方向控制脚。硬件连接到 U9 的 RO、DI、DE/RE 控制端。"
    if s.startswith("rs485serial.setHwFlowCtrlMode"):
        return "关闭硬件流控。RS485 半双工不使用 RTS/CTS 那种硬件流控。"
    if s.startswith("rs485serial.setMode"):
        return "把 UART1 设置为 RS485 半双工模式。发送和接收共用一对 A/B 差分线。"
    if s.startswith("rs485serial.setTimeout"):
        return "设置 RS485 读取超时时间，避免一直卡在等待串口数据。"
    if s.startswith("rs485serial.onReceive"):
        return "注册 RS485 接收回调。一旦 RS485 收到数据，就调用 RS485CMDHandle。"
    if s == "void RS485CMDHandle(){":
        return "RS485 命令处理函数。逻辑和 USB 串口命令类似，只是数据来源变成 U9 RS485。"
    if s == "if(rs485serial.available() > 0){":
        return "判断 RS485 串口是否收到数据。"
    if s == "String SerCmd = rs485serial.readStringUntil(' ');":
        return "从 RS485 读取命令字符串，例如 CH1、CH2、DUALCH、RST。"
    if s == "uint16_t chargeTime = rs485serial.parseInt();":
        return "从 RS485 读取命令后面的加热时间数字，单位 ms。"
    if s == "while(rs485serial.read() > 0);":
        return "清空 RS485 接收缓冲区剩余字符。"
    if s == "void LED_Toggle(){":
        return "运行灯翻转函数。定时器每 500 ms 调用一次。"
    if s.startswith("digitalWrite(RUN_LED_IO, !digitalRead"):
        return "读取当前运行灯电平并取反输出，实现 LED 闪烁。说明 ESP32 程序没有死机。"
    if s in ["{", "}", "};"]:
        return "代码块边界，用来表示函数、if 分支或循环的开始/结束。"
    if s.startswith("/*") or s.startswith("*") or s.endswith("*/"):
        return "多行注释，用来说明后面函数的用途，不参与程序运行。"
    return "这一行属于当前代码块的普通 C++/Arduino 语句，主要服务于上面所述流程；若要精确到引脚，需要结合 Marcos.h 中的宏定义。"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_font(run, name="Microsoft YaHei", size=10, bold=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_heading(doc, text, level=1):
    p = doc.add_heading("", level=level)
    run = p.add_run(text)
    set_font(run, size=16 if level == 1 else 13, bold=True)
    return p


def add_para(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        r = p.add_run(bold_prefix)
        set_font(r, bold=True)
        r2 = p.add_run(text[len(bold_prefix):])
        set_font(r2)
    else:
        r = p.add_run(text)
        set_font(r)
    return p


def add_table_header(table, headers):
    row = table.rows[0]
    for i, h in enumerate(headers):
        row.cells[i].text = ""
        r = row.cells[i].paragraphs[0].add_run(h)
        set_font(r, bold=True)
        set_cell_shading(row.cells[i], "D9EAF7")


def build_doc():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(1.5)
    sec.bottom_margin = Cm(1.5)
    sec.left_margin = Cm(1.4)
    sec.right_margin = Cm(1.4)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("SMA 双丝驱动代码完整逐行注释\n硬件调用与工作原理说明")
    set_font(r, size=18, bold=True)

    add_para(doc, "这份文档是给新手看的：它不是只解释程序语法，而是把代码、ESP32 功能、原理图硬件、SMA 加热流程放在一起讲。")
    add_para(doc, "先给结论：这份原始代码主要是“定时通电 + 采样 + 过流保护”，不是连续 PWM 闭环控制。它通过 PWRUP_IO 打开/关闭加热母线，按命令让 CH1/CH2/DUALCH 通电指定毫秒数。")

    add_heading(doc, "1. 硬件和代码的对应关系", 1)
    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    add_table_header(table, ["硬件模块", "原理图/器件", "代码入口", "通俗解释"])
    rows = [
        ("主控", "ESP32-PICO-D4 / U8", "setup(), loop(), digitalWrite(), Serial", "整块板的大脑，负责收命令、开关电源、读取 ADC、打印数据。"),
        ("USB 调试串口", "ESP32 USB/UART0", "Serial.begin(), SerialCMDGet()", "电脑直接发 CH1 100 这类命令，也能看实时电流和电压。"),
        ("RS485 通信", "U9 SIT3485EUA", "HardwareSerial(1), RS485_Bus_Init()", "远距离通信接口，适合以后机器人主控或上位机发命令。"),
        ("总电源开关", "Q2 高边 MOS + U15 MMBT3904", "PWRUP_IO, BusPowerUp(), BusPowerDown()", "控制 SMA 加热母线 VCC2 是否有电。原代码控制的是总开关。"),
        ("电流采样", "R_SENSE_L/R + AD8226 U13/U14", "ADCreadCH1(), ADCreadCH2()", "采样电阻产生很小压降，AD8226 放大后送 ADS1115。"),
        ("ADC 采样", "ADS1115 U6", "ChannelADCInit(), ChannelADCActVolGet()", "把模拟电压变成数字量，ESP32 通过 I2C 读取。"),
        ("运行灯", "RUN LED", "RUN_LED_IO, LED_Toggle()", "程序运行时闪烁，加热时也会改变状态。"),
        ("过流保护", "软件判断 + 总电源关断", "OverCurrentHandle()", "电流超过 protectCurr 就调用 BusPowerDown 关电。"),
    ]
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = text
            for p in cells[i].paragraphs:
                for run in p.runs:
                    set_font(run, size=9)

    add_heading(doc, "2. 先看整体运行流程", 1)
    for t in [
        "1. 上电后 ESP32 进入 setup()。",
        "2. 初始化 USB 串口、RS485、PCA9535、运行灯 IO、总电源控制 IO、ADS1115。",
        "3. 程序开启几个 Ticker 定时器：100 ms 查一次 USB 命令，500 ms 闪一次灯。",
        "4. 电脑或 RS485 发送 CH1 100 / CH2 100 / DUALCH 100。",
        "5. 程序调用 BusPowerUp() 打开 Q2，让 VCC2 给 SMA 加热通道供电。",
        "6. 同时开启 ADCREAD 定时采样，读取电流和母线电压。",
        "7. 到达设定时间后 POWERTICKER 自动调用 BusPowerDown() 关断总电源。",
        "8. 如果采样时发现电流超过 protectCurr，也会提前关断。"
    ]:
        add_para(doc, t)

    add_heading(doc, "3. 完整代码逐行注释", 1)
    add_para(doc, "左边是你给的原始代码，右边是对应解释。为了方便阅读，我保留了原代码顺序。")
    code_table = doc.add_table(rows=1, cols=3)
    code_table.style = "Table Grid"
    code_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_table_header(code_table, ["行号", "原代码", "这行在干什么 / 调用哪个硬件"])
    for idx, line in enumerate(CODE.splitlines(), 1):
        cells = code_table.add_row().cells
        cells[0].text = str(idx)
        cells[1].text = line if line else " "
        cells[2].text = explain_line(line)
        for ci, cell in enumerate(cells):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            for p in cell.paragraphs:
                for run in p.runs:
                    if ci == 1:
                        set_font(run, name="Consolas", size=8)
                    else:
                        set_font(run, size=8)

    add_heading(doc, "4. 关键函数按硬件重新解释", 1)
    blocks = [
        ("setup()", "初始化阶段。目的不是让 SMA 立即动作，而是先把所有硬件放到安全状态：串口打开、RS485 打开、ADC 打开、运行灯可控、PWRUP_IO 默认 LOW，保证加热母线默认关闭。"),
        ("SerialCMDGet()", "电脑 USB 命令入口。你在串口助手输入 CH1 100，它会读取 CH1 和 100，然后打开总电源，启动 CH1 采样，并预约 100 ms 后关断。"),
        ("RS485CMDHandle()", "RS485 命令入口。逻辑和 USB 几乎一样，只是命令来自 U9 RS485 芯片。以后机器人主控可以通过 RS485 给这块板发命令。"),
        ("BusPowerUp()", "把 PWRUP_IO 拉高，经 U15 驱动 Q2，让 VCC2 母线有电。注意：这只是总加热电源开关，不是精细 PWM。"),
        ("BusPowerDown()", "把 PWRUP_IO 拉低，关闭 Q2，切断 SMA 加热电源，同时停止 ADC 定时采样。"),
        ("ADCread()/ADCreadCH1()/ADCreadCH2()", "通过 ADS1115 读取电流和电压。CH2 使用 AIN0，母线电压使用 AIN2，CH1 使用 AIN3。换算公式依赖采样电阻、AD8226 增益和分压比。"),
        ("OverCurrentHandle()", "软件过流保护。电流大于 protectCurr 就关断总电源，防止 SMA 过热或驱动管过流。"),
        ("LED_Toggle()", "运行灯翻转。它不控制 SMA，只告诉你 ESP32 程序还在正常跑。"),
    ]
    for name, desc in blocks:
        add_para(doc, f"{name}：{desc}", bold_prefix=f"{name}：")

    add_heading(doc, "5. 对你当前双丝拮抗平台的关键提醒", 1)
    reminders = [
        "原代码没有真正实现左右两根 SMA 的独立 PWM 占空比控制。它更像是“打开总电源，通电指定时间，然后关断”。",
        "你现在新增了 Q3/Q4 AO3400A 低边 NMOS 后，后续代码应该增加 SMA_L_PWM 和 SMA_R_PWM 的 ledcWrite() 控制，才能给左右 SMA 不同 PWM。",
        "如果以后要位置闭环：磁栅尺 A/B/Z 进入 ESP32 后，需要先解码位移，再用目标位置 - 当前位移得到误差，最后调左右 PWM。",
        "电流采样仍然有价值：它可以做保护，也可以作为 PINN/模型输入，帮助估计 SMA 温度、电阻变化和相变状态。",
        "写论文时，这块板可以描述为：双通道 SMA 加热驱动 + 电流/电压采集 + 位移反馈接口 + RS485/USB 通信。"
    ]
    for t in reminders:
        add_para(doc, "• " + t)

    add_heading(doc, "6. 你最关心的答案：现在是不是 PWM 控制？", 1)
    add_para(doc, "不是严格意义上的 PWM 控制。")
    add_para(doc, "这段代码里对 SMA 加热的核心动作是 digitalWrite(PWRUP_IO, HIGH/LOW)，也就是打开或关闭总电源。Ticker 只负责“开多久以后关掉”，不是在快速改变占空比。")
    add_para(doc, "如果你要做拮抗式位置控制，下一版代码建议改成：PWRUP_IO 作为总使能，SMA_L_PWM 和 SMA_R_PWM 分别用 ESP32 LEDC PWM 输出到 Q3/Q4 栅极。")

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build_doc()
    print(path)
