# EPD porting

Inspired by [EPD-nRF5](https://github.com/tsl0922/EPD-nRF5)
But nRF51 is end of life, so port to nRF52.

* Not Keil C, use armgcc
* No jtag, use st-link
* Albubu 2.13 250x122
* Sorafree SF-E2E42R 4.2 inch EPD
* [Web Update](https://chiniu.github.io/)

## nRF51 version

[nRF51-EPD](https://github.com/chiniu/EPD-nRF51)

## nRF52

| part | IC |
| ---- | ---- |
| pca10040 | nRF52832 |
| pca10040e | nRF52810 |
| pca10056 | nRF52840 |
| pca10056e | nRF52811 |
| pca10100 | nRF52833 |
| pca10100e | nRF52820 |

Noriic softdevice [naming rule](https://blog.csdn.net/chengbaojin/article/details/103744373)
[52832 52810 compare](https://raytaccorpblog.wordpress.com/2017/12/21/nordic-nrf51822-vs-nrf52832-vs-nrf52810-%E6%96%B9%E6%A1%88%E8%A6%8F%E6%A0%BC%E6%AF%94%E8%BC%83%E8%A1%A8/)

Target EPD is with nRF52810.

## nRF52810 SW

codebase

~/src/nRF52/DeviceDownload/nRF5_SDK_17.1.0_ddde560/
Build
~/src/nRF52/DeviceDownload/nRF5_SDK_17.1.0_ddde560/examples/ble_peripheral/ble_app_uart/pca10040e/s112/armgcc$ make

[Toolchain](https://developer.arm.com/downloads/-/gnu-rm)
Must be this version, armgcc V13 will have below issue:

```text
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-closer.o): in function `_close_r':
closer.c:(.text._close_r+0xc): warning: _close is not implemented and will always fail
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-closer.o): note: the message above does not take linker garbage collection into account
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-lseekr.o): in function `_lseek_r':
lseekr.c:(.text._lseek_r+0x10): warning: _lseek is not implemented and will always fail
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-lseekr.o): note: the message above does not take linker garbage collection into account
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-readr.o): in function `_read_r':
readr.c:(.text._read_r+0x10): warning: _read is not implemented and will always fail
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-readr.o): note: the message above does not take linker garbage collection into account
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-writer.o): in function `_write_r':
writer.c:(.text._write_r+0x10): warning: _write is not implemented and will always fail
/opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/bin/ld: /opt/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi/bin/../lib/gcc/arm-none-eabi/13.3.1/../../../../arm-none-eabi/lib/thumb/v7e-m/nofp/libc_nano.a(libc_a-writer.o): note: the message above does not take linker garbage collection into account
   text   data    bss    dec    hex filename
  11952     40   1688  13680   3570 _build/nrf52810_xxaa.out
Preparing: _build/nrf52810_xxaa.hex
Preparing: _build/nrf52810_xxaa.bin
DONE nrf52810_xxaa
```

## lock

```text
nRF52 device has a CTRL-AP dedicated to recover the device from AP lock.
A high level adapter (like a ST-Link) you are currently using cannot access
the CTRL-AP so 'nrf52_recover' command will not work.
Do not enable UICR APPROTECT.
```

## Unlock

```text
~/Downloads/xpack-openocd-0.11.0-1$ ./bin/openocd -f scripts/interface/stlink-dap.cfg -f target/nrf52.cfg -c "telnet_port pipe;tcl_port disabled;gdb_port disabled;log_output"
xPack OpenOCD, x86_64 Open On-Chip Debugger 0.11.0-00155-ge392e485e (2021-03-15-16:43)
Licensed under GNU GPL v2
For bug reports, read
 http://openocd.org/doc/doxygen/bugs.html
Info : auto-selecting first available session transport "dapdirect_swd". To override use 'transport select <transport>'.
Info : tcl server disabled
Info : STLINK V2J27S6 (API v2) VID:PID 0483:3748
Info : Target voltage: 3.229005
Info : Unable to match requested speed 1000 kHz, using 950 kHz
Info : Unable to match requested speed 1000 kHz, using 950 kHz
Info : clock speed 950 kHz
Info : stlink_dap_op_connect(connect)
Info : SWD DPIDR 0x2ba01477
Info : nrf52.cpu: hardware has 6 breakpoints, 4 watchpoints
Error: nrf52.cpu -- clearing lockup after double fault
Polling target nrf52.cpu failed, trying to reexamine
Info : nrf52.cpu: hardware has 6 breakpoints, 4 watchpoints
Info : gdb port disabled
reset init
Info : accepting 'telnet' connection from pipe
��������Open On-Chip Debugger
> reset init
target halted due to debug-request, current mode: Thread 
xPSR: 0x01000000 pc: 0xfffffffe msp: 0xfffffffc
target halted due to debug-request, current mode: Thread 
xPSR: 0x01000000 pc: 0xfffffffe msp: 0xfffffffc
> nrf52_recover
nrf52_recover
Waiting for chip erase...
Waiting for chip erase...
nrf52.cpu device has been successfully erased and unlocked.
nrf52.cpu device has been successfully erased and unlocked.
> Error: nrf52.cpu -- clearing lockup after double fault
nrf52.cpu -- clearing lockup after double fault
> Polling target nrf52.cpu failed, trying to reexamine
Polling target nrf52.cpu failed, trying to reexamine
> Info : nrf52.cpu: hardware has 6 breakpoints, 4 watchpoints
nrf52.cpu: hardware has 6 breakpoints, 4 watchpoints
>

```

## HW Albubu 2.13 250x122

MCU: n52810, package: QFN48
EPD: [GDEY0213D33LT](https://www.good-display.com/product/493.html) or [GDEY0213B74](https://www.good-display.com/product/391.html)
DRIVER IC:SSD1680A or SSD1680Z

### Schematic

Reset pad: P0.21
MP_D/L pad: P0.22 --> UART TX

### Flash: ubknown

### LED

R: P0.18
G: P0.17
B: P0.16

### EPD

MCU P0.07 EPD-Power/LDO?
The default four-wire SPI, if the user wants to use three wires, you need to connect the BS pin to a high level.

| PinNo | Symbol | MCU |
| --- | --- | --- |
| 1 | NC | |
| 2 | GDR | |
| 3 | RESE | |
| 4 | NC | |
| 5 | VSH2 | |
| 6 | TSCL | |
| 7 | TSDA | |
| 8 | BS1 | P0.02|
| 9 | BUSY | P0.03|
| 10 | RES# | P0.04 |
| 11 | D/C# | P0.05 |
| 12 | CS# | P0.06 |
| 13 | SCL | P0.19 |
| 14 | SDA | P0.20 |
| 15 | VDDIO | |
| 16 | VCI | |
| 17 | VSS | |
| 18 | VDD | |
| 19 | VPP | |
| 20 | VSH1 | |
| 21 | VGH | |
| 22 | VSL | |
| 23 | VGL | |
| 24 | VCOM | |

## HW Soarfree SF-E2E42R

MCU: n52810, package: QFN48
EPD: DEPG0420 series E-Paper (400×300) 4.2, pin definition as GDEY042Z98
DRIVER IC:SSD1619
[REF](https://blog.csdn.net/weixin_43550576/article/details/137375815)

[EpaperDrive](https://github.com/HalfSweetStudio/EPaperDrive)

### Schematic

P1 -> P8/2 -> R6 -> MCU PIN26(SWDIO)
P2 -> P8/3 -> R10 -> R1(MCU-side) -> MCU PIN25(SWDCLK)
P8/6 -> R7 -> MCU PIN27 (P0.22)
R8/7 -> R11 -> MCU PIN28 (P0.23)
P8/1 -> VCC
P8/4 -> ground
P8/8 -> ground

### Flash: PUYA P25Q40H (40MBit)

| PinNo | Symbol | MCU |
| --- | --- | --- |
| 1 | CS# | Pin11, P0.9|
| 2 | SO/SIO1 | Pin12, P0.10 |
| 3 | WP#/SIO2 | Pin14, P0.11|
| 4 | GND | |
| 5 | SI/SI00 | Pin8, P0.06|
| 6 | SCLK | Pin9, P0.07|
| 7 | HOLD# | Pin10, P0.8 |
| 8 | Vcc | |

| 0  | |
|---|---|
| 1 | 8 |
| 2 | 7 |
| 3 | 6 |
| 4 | 5 |

### LED

MCU: P16, P0.13

examples/peripheral/blinky/

ben@ben-Latitude-7330:~/Downloads/xpack-openocd-0.11.0-1/scripts$ ../bin/openocd -f interface/stlink-v2.cfg -f target/nrf52.cfg -c "init ;halt; nrf5 mass_erase; program ../nrf52810_xxaa.hex verify; reset"

### NRF log_output

examples/peripheral/saadc/

### BLE example

examples/ble_peripheral/ble_app_blinky

No external 32.768kHz crystal, use internal RC oscillator.
[Ref](https://blog.csdn.net/ZHONGCAI0901/article/details/110955946)
Flase softdevice first then application.

```bash
bin/openocd -f interface/stlink-v2.cfg -f target/nrf52.cfg -c "init ;halt;nrf5 mass_erase; program ./ble_app_blinky_pca10040e_s112.hex verify; reset"
bin/openocd -f interface/stlink-v2.cfg -f target/nrf52.cfg -c "init ;halt; program ./nrf52810_xxaa.hex verify; reset;exit"
```

### EPD

MCU Pin4, P0.02 EPD-Power/LDO?
The default four-wire SPI, if the user wants to use three wires, you need to connect the BS pin to a high level.

| PinNo | Symbol | MCU |
| --- | --- | --- |
| 1 | NC | |
| 2 | GDR | |
| 3 | RESE | |
| 4 | NC | |
| 5 | VSH2 | |
| 6 | TSCL | |
| 7 | TSDA | |
| 8 | BS1 | Pin17, P0.14|
| 9 | BUSY | Pin18, P0.15|
| 10 | RES# | Pin19, P0.16 |
| 11 | D/C# | Pin20, P0.17 |
| 12 | CS# | Pin21, P0.18 |
| 13 | SCL | Pin22, P0.19 |
| 14 | SDA | Pin23, P0.20 |
| 15 | VDDIO | |
| 16 | VCI | |
| 17 | VSS | |
| 18 | VDD | |
| 19 | VPP | |
| 20 | VSH1 | |
| 21 | VGH | |
| 22 | VSL | |
| 23 | VGL | |
| 24 | VCOM | |

## PlatformIo

[Ref](https://docs.platformio.org/en/latest/platforms/nordicnrf52.html#platform-nordicnrf52)
[Ref HW board](https://docs.platformio.org/en/latest/boards/nordicnrf52/nrf52_dk.html#hardware)

## ST-Link

[nucleo as st-link](https://coldnew.github.io/3250fe0b/)
[st-link to jlink](https://www.segger.com/products/debug-probes/j-link/models/other-j-links/st-link-on-board/#getting-started-with-st-link-on-board)

```text

The +3.3V (CN6 pin 4 or CN7 pin 12 and 16) can be used also as power supply output. The
current is limited by the maximum current capability of the regulator U4 (500 mA max).

```

## BLE

Ubuntu BLE scan, use bluetoothctl NOT hcitool
[Ref](https://stackoverflow.com/questions/70777475/hcitool-lescan-returns-an-i-o-error-on-manjaro)

```bash
bluetoothctl

menu scan
transport le
back
scan on

```

Use bluepy (pyenv)

```bash

cd ~/src/nRF52/python
source ./set-py.sh
sudo /home/ben/.pyenv/shims/blescan

```
