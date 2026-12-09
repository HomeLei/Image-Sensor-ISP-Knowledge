**English** | [简体中文](../../zh-CN/03_Sensor_Timing/01_Clock_Tree.md) | [한국어](../../ko-KR/03_Sensor_Timing/01_Clock_Tree.md)

# 03.1 Clock Tree

Most CSI-2 sensors have two clock domains. One drives the **pixel array and ADC timing** and sets line time and frame rate. The other drives the **MIPI transmitter** and sets how fast data leaves the chip. Both are often derived from one PLL, and the output FIFO between them limits how far their rates may differ. Some sensors have no separate output clocks at all: the Linux CCS PLL code has a flag for a sensor that "doesn't have OP clocks at all" [1]. Most frame-rate and link bring-up bugs come from mixing up the clocks of these domains.

## 1. Definitions

| Clock | Also called | What it is | Unit |
|---|---|---|---|
| External clock $f_\text{ext}$ | INCK, EXTCLK, MCLK, XCLK | Reference clock supplied by the SoC or an oscillator. Input to the PLL | Hz |
| PLL output $f_\text{pll}$ | VCO clock | $f_\text{ext}$ divided by a pre-divider, multiplied by the PLL multiplier | Hz |
| Pixel rate $f_\text{pix}$ | pixel-array rate; Linux `V4L2_CID_PIXEL_RATE` | Rate at which the pixel array is read, in pixels per second. In this chapter HTS is counted in periods of $f_\text{pix}$. In the CCS model $f_\text{pix} = \text{vt\_pix\_clk} \times N_\text{VT lanes}$, so it equals the VT pixel clock only when there is one pixel path [1] | pixel/s |
| VT pixel clock | PCLK, `vt_pix_clk` | Video-timing clock at the end of the VT branch | Hz |
| OP clocks | `op_sys_clk`, `op_pix_clk` | Operational (output) timing clocks that feed the MIPI transmitter and output FIFO | Hz |
| Link frequency $f_\text{link}$ | `link_freq`, `link-frequencies` | Frequency of the CSI-2 bus clock. For D-PHY $f_\text{link} = 1/(2\,\mathrm{UI})$ | Hz |
| Lane bit rate $R_\text{lane}$ | data rate per lane, Mbps/lane | Bits per second carried by one data lane | bit/s |

Figure 3-1 shows the generic structure. The names follow the PLL model used by the Linux CCS driver, which "corresponds to MIPI CCS 1.1" [2][3]: a front end (`pre_pll_clk_div`, `pll_multiplier`; a second front end on dual-PLL sensors) and two back ends (`sys_clk_div`, `pix_clk_div`) for the video-timing (VT) and operational (OP) branches.

![Figure 3-1. Sensor clock tree](../../../assets/03_Sensor_Timing/fig3-1_clock_tree.svg)

*Figure 3-1. Generic sensor clock tree. The VT branch sets the pixel rate that HTS counts; the OP branch sets the MIPI link rate.*

> **Vendor differences.** Register names, the number of dividers, and whether VT and OP share one PLL all differ between sensor families. The CCS model is a reference for understanding, not a description of any particular sensor. Always map the clock tree from the datasheet.

## 2. Relations

**PLL.** In the simple single-PLL case:

$$
f_\text{pll} = \frac{f_\text{ext}}{\text{pre\_pll\_clk\_div}} \times \text{pll\_multiplier}
$$

Each branch then divides $f_\text{pll}$ down. The PLL input after the pre-divider and the VCO output must stay inside the ranges given in the datasheet. Those limits are sensor specific.

**Link frequency and lane bit rate (D-PHY).** The Linux control reference defines `V4L2_CID_LINK_FREQ` for CSI-2 as $1/(2\,\mathrm{UI})$, where UI is one bit period on a lane [4]. A D-PHY lane transfers data on both clock edges, so:

$$
R_\text{lane} = 2\,f_\text{link} \qquad \text{(D-PHY)}
\tag{3.1}
$$

The device-tree binding says the same thing in different words: `link-frequencies` is "the actual frequency of the bus, not bits per clock per lane value" [5].

**Pixel rate on the bus.** The Linux transmitter/receiver guide gives the CSI-2 bus pixel rate as [6]:

$$
f_\text{pix,bus} = \frac{f_\text{link} \times 2 \times N_\text{lane} \times 16}{k \times \text{bpp}},
\qquad k = 16\ \text{(D-PHY)},\ k = 7\ \text{(C-PHY, 16b/7s)}
\tag{3.2}
$$

| Symbol | Meaning | Unit |
|---|---|---|
| $f_\text{link}$ | `V4L2_CID_LINK_FREQ` value | Hz |
| $N_\text{lane}$ | number of data lanes (D-PHY) or trios (C-PHY) | – |
| bpp | bits per pixel on the bus (RAW10 → 10) | bit |
| $k$ | 16 for D-PHY; 7 for C-PHY as given in the Linux guide, which corresponds to the 6-wirestate 16b/7s encoding (16 bits per 7 symbols on a three-wire trio). C-PHY v3.0 added an 18-wirestate 32b/9s encoding [10], which (3.2) does not cover | – |

The same guide warns that this bus pixel rate "is not the same thing as" the pixel-array rate reported by `V4L2_CID_PIXEL_RATE` [6]. The array rate (VT domain) sets the frame timing; the bus rate (OP domain) must be high enough to carry the data (03.3). Some sensors keep them equal; others run the link faster and buffer lines.

## 3. Worked examples from public driver source

These constants come from mainline Linux drivers, not datasheets. They show how the formulas above fit real code.

| Driver | External clock | Link frequency | Lanes, format | Lane bit rate (3.1) | Bus pixel rate (3.2) | `PIXEL_RATE` in driver |
|---|---|---|---|---|---|---|
| imx219 [7] | 24 MHz (only value accepted) | 456 MHz | 2, RAW10 | 912 Mbit/s | 182.4 Mpixel/s | 182.4 Mpixel/s |
| imx290 [8] | 37.125 or 74.25 MHz | 445.5 MHz (1080p) | 2, RAW12 | 891 Mbit/s | 148.5 Mpixel/s | 148.5 Mpixel/s |
| imx290 [8] | 37.125 or 74.25 MHz | 222.75 MHz (1080p) | 4, RAW12 | 445.5 Mbit/s | 148.5 Mpixel/s | 148.5 Mpixel/s |

The imx290 driver comments state the pairs directly, for example "222.75MHz or 445.5Mbit/s per lane" [8], which is equation (3.1). In all three rows the lane bit rate equals $f_\text{pix} \times \text{bpp} / N_\text{lane}$: these drivers size the link to carry pixels as fast as the array produces them (03.3, equation 3.10). With RAW10 on the same imx290 link the bus pixel rate would be 178.2 Mpixel/s: higher than the array rate, so the link has spare capacity. The ov5640 driver goes the other way and derives the link frequency from the pixel rate with `link_freq = pixel_rate * bpp / (2 * num_lanes)` [9].

## 4. In a driver

- The external clock frequency is usually given in the device tree and checked in `probe()`. The imx219 driver rejects anything other than 24 MHz [7]; the imx290 driver accepts 37.125 or 74.25 MHz and programs `INCKSEL` registers accordingly [8].
- PLL settings are usually part of the mode or link-frequency tables, not computed at run time. Drivers expose the array pixel rate as a read-only control (`V4L2_CID_PIXEL_RATE`) [4]. User-selectable link frequencies are exposed as an integer menu (`V4L2_CID_LINK_FREQ`); a driver whose link frequency is not user-configurable "should report it through the `.get_mbus_config()` subdev pad operation" instead [6].
- The CSI-2 receiver reads the link frequency from the sensor sub-device ("Receiver drivers should use `v4l2_get_link_freq()`") to configure its D-PHY timing [6]. A wrong value here can make the receiver fail even when the sensor works.

## 5. Common mistakes and debugging

| Symptom | Likely cause | Check |
|---|---|---|
| Sensor driver fails to probe ("link frequency not supported"), or the receiver reports errors or no data | `link-frequencies` written as bit rate (2× too high). Drivers that match DT against their own table (imx219 uses `v4l2_link_freq_to_bitmap()` [7]) fail at probe; otherwise the receiver gets a wrong value | Compare the DT value with (3.1); the value is the clock frequency |
| Frame rate off by a constant factor | Pixel rate taken from the wrong domain (OP instead of VT), the VT-lane factor of the CCS model ignored, or the sensor counts HTS in a different clock | Recompute with the clock that HTS actually counts (03.2) |
| No I²C ACK or sensor does not stream | External clock missing or outside range; PLL not locked | Scope the MCLK pin; check DT `clock-frequency`; check the datasheet power-up order |
| Works at one mode only | PLL tables tied to one link frequency | Check each mode's PLL and link-frequency pair |

## References

1. Linux kernel source, `drivers/media/i2c/ccs-pll.h` and `ccs-pll.c` (`CCS_PLL_FLAG_NO_OP_CLOCKS`, `CCS_PLL_FLAG_FIFO_DERATING`, `pixel_rate_pixel_array = pix_clk_freq_hz * vt_lanes`): <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ccs-pll.c>
2. Linux kernel documentation, *MIPI CCS camera sensor driver* (PLL calculator, `struct ccs_pll`): <https://docs.kernel.org/driver-api/media/drivers/ccs/ccs.html>
3. MIPI Alliance, *Camera Command Set* v1.1.1: <https://www.mipi.org/specifications/camera-command-set>
4. Linux kernel documentation, *Image Process Control Reference* (`V4L2_CID_LINK_FREQ`, `V4L2_CID_PIXEL_RATE`): <https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-process.html>
5. Linux device-tree binding `video-interfaces.yaml` (`link-frequencies`, `data-lanes`): <https://www.kernel.org/doc/Documentation/devicetree/bindings/media/video-interfaces.yaml>
6. Linux kernel documentation, *Pixel data transmitter and receiver drivers*: <https://docs.kernel.org/driver-api/media/tx-rx.html>
7. Linux driver `imx219.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx219.c>
8. Linux driver `imx290.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/imx290.c>
9. Linux driver `ov5640.c`: <https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ov5640.c>
10. MIPI Alliance, *C-PHY* specification overview (6-wirestate 16b7s, 18-wirestate 32b9s since v3.0): <https://www.mipi.org/specifications/c-phy>

---

[03 Sensor Timing](README.md) | [Next: 03.2 Line and Frame Timing →](02_Line_and_Frame_Timing.md)
