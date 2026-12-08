"""A minimal ISP pipeline in pure NumPy.

Steps: BLC -> AWB (gray world) -> bilinear demosaic -> CCM -> sRGB gamma.

With no arguments, the script builds a synthetic RGGB RAW10 frame (with black
level, a warm color cast and noise), runs the pipeline and writes PPM images
next to this file. Pass a RAW file to process real data instead:

    python simple_isp_pipeline.py                      # synthetic demo
    python simple_isp_pipeline.py frame.raw 1920 1080  # 16-bit little-endian, unpacked RAW10, RGGB

PPM files open in most image viewers (GIMP, IrfanView, Photoshop, VS Code extensions).
If Pillow is installed, PNG copies are written as well.
"""
import os
import sys

import numpy as np

BIT_DEPTH = 10
BLACK_LEVEL = 64
WHITE_LEVEL = (1 << BIT_DEPTH) - 1

# Example color correction matrix (sensor RGB -> linear sRGB). Each row sums to 1,
# so neutral gray stays neutral. Real CCMs come from calibration (see chapter 11).
CCM = np.array([
    [1.60, -0.40, -0.20],
    [-0.30, 1.50, -0.20],
    [-0.10, -0.50, 1.60],
])


# --------------------------------------------------------------------------- #
# Synthetic sensor
# --------------------------------------------------------------------------- #
def make_scene(h=240, w=320):
    """Linear RGB scene in [0, 1]: a gray ramp on top and color patches below."""
    scene = np.zeros((h, w, 3))
    ramp = np.linspace(0.02, 0.9, w)
    scene[: h // 3] = ramp[None, :, None]
    colors = [(0.6, 0.1, 0.1), (0.1, 0.5, 0.1), (0.1, 0.1, 0.6),
              (0.6, 0.6, 0.1), (0.1, 0.5, 0.6), (0.6, 0.2, 0.5),
              (0.18, 0.18, 0.18), (0.8, 0.8, 0.8)]
    pw = w // 4
    ph = (h - h // 3) // 2
    for i, c in enumerate(colors):
        y0 = h // 3 + (i // 4) * ph
        x0 = (i % 4) * pw
        scene[y0:y0 + ph, x0:x0 + pw] = c
    return scene


def simulate_raw(scene, illuminant=(1.0, 0.85, 0.55), seed=0):
    """Scene -> RGGB RAW10 with black level, color cast, shot and read noise."""
    rng = np.random.default_rng(seed)
    sensor_rgb = scene @ np.linalg.inv(CCM).T          # undo the CCM: sensor color space
    sensor_rgb = np.clip(sensor_rgb, 0, None) * np.array(illuminant)

    h, w, _ = sensor_rgb.shape
    mosaic = np.empty((h, w))
    mosaic[0::2, 0::2] = sensor_rgb[0::2, 0::2, 0]     # R
    mosaic[0::2, 1::2] = sensor_rgb[0::2, 1::2, 1]     # Gr
    mosaic[1::2, 0::2] = sensor_rgb[1::2, 0::2, 1]     # Gb
    mosaic[1::2, 1::2] = sensor_rgb[1::2, 1::2, 2]     # B

    full_well = 4000.0                                 # electrons at signal = 1.0
    electrons = rng.poisson(np.clip(mosaic, 0, 1) * full_well)
    dn = electrons / full_well * (WHITE_LEVEL - BLACK_LEVEL) + BLACK_LEVEL
    dn += rng.normal(0, 2.0, dn.shape)                 # read noise in DN
    return np.clip(np.round(dn), 0, WHITE_LEVEL).astype(np.uint16)


# --------------------------------------------------------------------------- #
# ISP blocks
# --------------------------------------------------------------------------- #
def blc(raw):
    """Black level correction, normalized to [0, 1]."""
    return np.clip((raw.astype(np.float64) - BLACK_LEVEL) / (WHITE_LEVEL - BLACK_LEVEL), 0, 1)


def awb_gray_world(raw):
    """Gray world AWB on an RGGB mosaic. Returns (r_gain, b_gain)."""
    r = raw[0::2, 0::2].mean()
    g = (raw[0::2, 1::2].mean() + raw[1::2, 0::2].mean()) / 2
    b = raw[1::2, 1::2].mean()
    return g / r, g / b


def apply_wb(raw, r_gain, b_gain):
    out = raw.copy()
    out[0::2, 0::2] *= r_gain
    out[1::2, 1::2] *= b_gain
    return np.clip(out, 0, 1)


def conv3x3(img, k):
    p = np.pad(img, 1, mode="reflect")
    h, w = img.shape
    out = np.zeros_like(img)
    for dy in range(3):
        for dx in range(3):
            if k[dy, dx]:
                out += k[dy, dx] * p[dy:dy + h, dx:dx + w]
    return out


def demosaic_bilinear(raw):
    """Bilinear demosaic for RGGB."""
    h, w = raw.shape
    r_mask = np.zeros((h, w)); r_mask[0::2, 0::2] = 1
    b_mask = np.zeros((h, w)); b_mask[1::2, 1::2] = 1
    g_mask = 1 - r_mask - b_mask
    k_g = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]]) / 4.0
    k_rb = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]]) / 4.0
    r = conv3x3(raw * r_mask, k_rb)
    g = conv3x3(raw * g_mask, k_g)
    b = conv3x3(raw * b_mask, k_rb)
    return np.stack([r, g, b], axis=-1)


def apply_ccm(rgb, ccm=CCM):
    return np.clip(rgb @ ccm.T, 0, 1)


def srgb_gamma(rgb):
    a = 0.055
    return np.where(rgb <= 0.0031308, 12.92 * rgb, (1 + a) * np.power(rgb, 1 / 2.4) - a)


def run_pipeline(raw):
    x = blc(raw)
    r_gain, b_gain = awb_gray_world(x)
    print(f"AWB gains: R = {r_gain:.3f}, B = {b_gain:.3f}")
    x = apply_wb(x, r_gain, b_gain)
    rgb = demosaic_bilinear(x)
    rgb = apply_ccm(rgb)
    return (srgb_gamma(rgb) * 255 + 0.5).astype(np.uint8)


# --------------------------------------------------------------------------- #
# I/O
# --------------------------------------------------------------------------- #
def save_image(path, rgb8):
    h, w, _ = rgb8.shape
    with open(path, "wb") as f:
        f.write(f"P6 {w} {h} 255\n".encode())
        f.write(rgb8.tobytes())
    print("saved", path)
    try:
        from PIL import Image
        png = os.path.splitext(path)[0] + ".png"
        Image.fromarray(rgb8).save(png)
        print("saved", png)
    except ImportError:
        pass


def raw_preview(raw):
    """Gray preview of the RAW mosaic before any processing."""
    g = (blc(raw) ** (1 / 2.2) * 255).astype(np.uint8)
    return np.repeat(g[..., None], 3, axis=-1)


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) == 4:
        path, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
        raw = np.fromfile(path, dtype="<u2", count=w * h).reshape(h, w)
    else:
        raw = simulate_raw(make_scene())
    save_image(os.path.join(out_dir, "output_raw_preview.ppm"), raw_preview(raw))
    save_image(os.path.join(out_dir, "output_isp.ppm"), run_pipeline(raw))


if __name__ == "__main__":
    main()
