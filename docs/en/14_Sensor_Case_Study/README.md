**English** | [简体中文](../../zh-CN/14_Sensor_Case_Study/README.md) | [한국어](../../ko-KR/14_Sensor_Case_Study/README.md)

# 14 Sensor Case Study

Using a generic MIPI CMOS sensor, this chapter walks through a full **sensor bring-up** and connects the earlier chapters. Numbers here are only illustrations; always follow the datasheet of the actual sensor.

## 1. What to read in the datasheet

| Section | Look for |
|---|---|
| Power and power-up sequence | Voltages, order, reset timing |
| Clock | Input clock range, PLL settings |
| Control interface | I²C address, register width, chip ID register |
| Output formats | Resolution, frame rate, bit depth, Bayer order, lane count |
| Timing | HTS, VTS, exposure and gain registers, when they take effect |
| Characteristics | QE, dynamic range, noise figures |

## 2. Bring-up steps

1. **Hardware check**: verify supply voltages, the MCLK waveform and the reset GPIO.
2. **I²C**: scan with `i2cdetect`, read the chip ID and compare with the datasheet.
3. **Load the init registers**: usually the vendor register list with PLL, resolution and MIPI settings.
4. **Configure the receiver**: SoC lane count, data type and link frequency must match the sensor (see [05 Sensor Interface](../05_Sensor_Interface/README.md)).
5. **Enable the test pattern**: color bars rule out optics and ISP and prove the data path.
6. **Capture real RAW**: check black level, Bayer order and brightness on a PC.
7. **Bring in ISP and 3A**: confirm AE converges and AWB looks right, then move on to calibration and tuning.

## 3. Troubleshooting

| Symptom | Check |
|---|---|
| No I²C ACK | Power, reset, MCLK, address (7-bit vs 8-bit notation), pull-ups |
| No MIPI data | Sensor not streaming; link rate outside receiver range |
| Test pattern OK, real image black | Exposure / gain not applied; lens cap on |
| Colors completely wrong (purple, green) | Wrong Bayer order; mirror/flip not reflected in the ISP |
| Fixed horizontal stripes | Supply noise, row noise, light flicker |
| Brightness pumping | AE oscillation; exposure and gain applied on different frames |
| Wrong frame rate | HTS, VTS or PCLK miscalculated |

## 4. Checklist

- [ ] Chip ID reads correctly
- [ ] Test pattern displays correctly
- [ ] Frame rate matches the calculated value
- [ ] Exposure and gain adjust linearly
- [ ] Mirror and flip work, with Bayer order updated
- [ ] Long runs show no dropped frames or CRC errors
- [ ] Works at high and low temperature

## 5. Summary

A full bring-up uses optics, sensor structure, timing, interfaces, image formats and ISP basics. Write up each new sensor bring-up as a case and add it to this chapter.

---

[← Previous: 13 Embedded Deployment](../13_Embedded_Deployment/README.md) | [Contents](../README.md)
