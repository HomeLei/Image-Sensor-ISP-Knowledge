# Examples / 示例代码 / 예제 코드

Code shared by all three languages. / 三种语言共用的示例代码。/ 세 언어가 함께 쓰는 예제 코드입니다.

| File | Description | 说明 | 설명 |
|---|---|---|---|
| [python/simple_isp_pipeline.py](python/simple_isp_pipeline.py) | Minimal ISP: BLC → AWB → Demosaic → CCM → Gamma | 最简 ISP 流程 | 가장 단순한 ISP 흐름 |

## Run / 运行 / 실행

```bash
pip install numpy          # Pillow is optional, for PNG output
python examples/python/simple_isp_pipeline.py
```

The script writes `output_raw_preview.ppm` and `output_isp.ppm` (plus `.png` if Pillow is installed) next to itself.
To process your own RAW (16-bit little-endian, unpacked RAW10, RGGB):

```bash
python examples/python/simple_isp_pipeline.py frame.raw 1920 1080
```

## Adding examples / 新增示例 / 예제 추가

- One folder per language or tool (`python/`, `c/`, `matlab/` ...).
- Keep comments in English so every reader can follow; explain concepts in the docs.
- Do not commit large RAW files; link to a public dataset instead (see [references](../references/README.md)).
