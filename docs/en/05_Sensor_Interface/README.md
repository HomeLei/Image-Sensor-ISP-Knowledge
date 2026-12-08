**English** | [简体中文](../../zh-CN/05_Sensor_Interface/README.md) | [한국어](../../ko-KR/05_Sensor_Interface/README.md)

# 05 Sensor Interface

The sensor sends images to the SoC over a data interface and takes register settings over a control interface.

## 1. Control interface

- **I²C / SCCB / CCI**: register configuration (resolution, frame rate, exposure, gain). Usually a 7-bit device address and 16-bit register addresses.
- **Control signals**: XCLR / RESET, PWDN, MCLK / INCK (input clock, often 24 MHz, 27 MHz or 37.125 MHz).
- **Power-up sequence**: supplies (AVDD, DVDD, DOVDD), clock and reset must follow the datasheet order, or the sensor may not start or may be damaged.

## 2. Data interfaces

| Interface | Notes | Typical use |
|---|---|---|
| DVP (parallel) | 8-12 data bits + PCLK/HSYNC/VSYNC | Low resolution, low cost |
| MIPI CSI-2 over D-PHY | Differential serial, 1/2/4 lanes, up to about 2.5-4.5 Gbps per lane | Phones, security, most embedded platforms |
| MIPI CSI-2 over C-PHY | 3-wire trios, better bandwidth efficiency | High-end phones |
| LVDS / SLVS / SLVS-EC | High-speed differential | Industrial, broadcast |
| GMSL / FPD-Link (SerDes) | Long reach over a single coax | Automotive |

## 3. MIPI CSI-2 basics

- **HS / LP modes**: high-speed mode carries data; low-power mode carries control states.
- **Packets**: short packets (frame start/end, line start/end) and long packets (image data).
- **Data types**: RAW8 = 0x2A, RAW10 = 0x2B, RAW12 = 0x2C, YUV422 8-bit = 0x1E, and so on.
- **Virtual channels (VC)**: separate several streams on one link, often for HDR exposures or aggregated sensors.

## 4. Bandwidth

$$
\text{Rate per lane} = \frac{W \times H \times \mathrm{FPS} \times \text{bpp}}{N_{\text{lane}}} \times (1 + \text{overhead})
$$

Example: 3840×2160, 30 fps, RAW10, 4 lanes. Payload is about $3840 \times 2160 \times 30 \times 10 \approx 2.49\,\text{Gbps}$, or about 622 Mbps per lane. With blanking and protocol overhead, a typical setting is 800 Mbps per lane or more.

Using HTS × VTS is more accurate, because the link time also covers blanking.

## 5. Common problems

- **No data**: check power, MCLK, reset, that the chip ID reads over I²C, and that the sensor is streaming.
- **CRC / ECC errors**: link rate too high, or signal integrity problems in traces or connectors.
- **Shifted or garbled image**: lane count, data type, resolution or lane order differ between the sensor and the SoC.

## Further reading

- MIPI Alliance CSI-2 / D-PHY specifications (members only; many public overviews exist)
- Linux kernel docs: `Documentation/driver-api/media/camera-sensor.rst`

---

[← Previous: 04 Sensor Noise](../04_Sensor_Noise/README.md) | [Contents](../README.md) | [Next: 06 Image Format →](../06_Image_Format/README.md)
