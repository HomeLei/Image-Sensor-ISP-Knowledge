# Assets / 图片资源 / 이미지 자원

Images shared by all three languages. / 三种语言共用的图片。/ 세 언어가 함께 쓰는 이미지입니다.

## Layout / 目录约定 / 폴더 규칙

```text
assets/
├── 01_Optics/
├── 02_Image_Sensor/
├── ...
└── 14_Sensor_Case_Study/
```

- Use the same folder name as the chapter. / 文件夹名与章节一致。/ 폴더 이름은 장 이름과 같게 합니다.
- File names: lowercase English with hyphens, e.g. `bayer-rggb.png`. / 文件名使用小写英文加连字符。/ 파일 이름은 소문자 영어와 하이픈을 씁니다.
- Prefer diagrams without embedded text, or provide one image per language: `isp-pipeline.en.png`, `isp-pipeline.zh-CN.png`, `isp-pipeline.ko-KR.png`.
- Only add images you made yourself or whose license allows redistribution, and note the source.

## Referencing an image / 在文档中引用 / 문서에서 참조

From `docs/<lang>/<chapter>/README.md`:

```markdown
![Bayer RGGB](../../../assets/02_Image_Sensor/bayer-rggb.png)
```
