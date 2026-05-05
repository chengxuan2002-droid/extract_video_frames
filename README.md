# 🎬 extract_video_frames - 视频抽帧CLI工具

一个功能强大、简单易用的Python命令行工具，帮助你从视频中快速抽取任意需求的图片帧。

## ✨ 特性

- **多维度抽帧模式**：
  - ⏱️ **时间间隔模式**：每隔N秒抽取一帧
  - 📅 **特定时段模式**：在指定时间段内抽取
  - ⏳ **特定时长模式**：从某时刻开始持续N秒
  - 🔢 **特定数量模式**：均匀抽取N帧
  - 🔀 **组合模式**：支持以上任意方式组合

- **丰富的输出选项**：
  - 支持多种图片格式（JPG/PNG/BMP/TIFF）
  - 可调节图片质量
  - 自定义文件名前缀和输出目录
  - 支持缩放和灰度转换

- **用户友好**：
  - 清晰的进度显示
  - 详细的错误提示
  - 完整的帮助文档
  - 视频信息预览

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 基本用法

```bash
# 查看帮助信息
python extract_video_frames.py --help

# 仅查看视频信息
python extract_video_frames.py video.mp4 --info-only
```

## 📖 使用示例

### 1️⃣ 时间间隔模式

每5秒抽取一帧：
```bash
python extract_video_frames.py video.mp4 --interval 5
```

### 2️⃣ 特定时段模式

在30秒到60秒之间抽取所有帧：
```bash
python extract_video_frames.py video.mp4 --start-time 30 --end-time 60
```

结合间隔使用（30-60秒内，每2秒一帧）：
```bash
python extract_video_frames.py video.mp4 --start-time 30 --end-time 60 --interval 2
```

### 3️⃣ 特定时长模式

从第10秒开始，持续15秒，每3秒抽一帧：
```bash
python extract_video_frames.py video.mp4 --start-time 10 --duration 15 --interval 3
```

### 4️⃣ 特定数量模式

在整个视频中均匀抽取20帧：
```bash
python extract_video_frames.py video.mp4 --count 20
```

在特定时段内均匀抽取10帧：
```bash
python extract_video_frames.py video.mp4 --start-time 5 --end-time 20 --count 10
```

### 5️⃣ 组合模式（高级）

从第10秒开始，每3秒抽一帧，最多50帧：
```bash
python extract_video_frames.py video.mp4 --start-time 10 --interval 3 --max-frames 50
```

### 6️⃣ 输出选项自定义

指定输出目录、格式和质量：
```bash
python extract_video_frames.py video.mp4 -i 5 \
    -o ./my_frames \
    -f png \
    -q 90 \
    -p screenshot
```

### 7️⃣ 高级选项

缩放到720p并转为灰度图：
```bash
python extract_video_frames.py video.mp4 --count 10 \
    --resize 1280x720 \
    --grayscale
```

显示详细输出信息：
```bash
python extract_video_frames.py video.mp4 -i 5 -v
```

## 📋 参数说明

### 必需参数

| 参数 | 说明 |
|------|------|
| `input_video` | 输入视频文件路径 |

### 输出选项

| 参数 | 简写 | 默认值 | 说明 |
|------|------|--------|------|
| `--output-dir` | `-o` | 视频同目录下的 `frames/` | 输出目录路径（不指定则自动在视频所在目录创建 frames 文件夹） |
| `--format` | `-f` | `jpg` | 图片格式 (jpg/jpeg/png/bmp/tiff) |
| `--quality` | `-q` | `95` | 图片质量 (1-100) |
| `--prefix` | `-p` | `frame` | 文件名前缀 |

### 抽帧模式

| 参数 | 简写 | 说明 |
|------|------|------|
| `--interval` | `-i` | 每隔 N 秒抽取一帧 |
| `--start-time` | - | 起始时间点（秒） |
| `--end-time` | - | 结束时间点（秒） |
| `--duration` | `-d` | 持续时长（秒） |
| `--count` | `-c` | 总共抽取 N 帧 |
| `--max-frames` | - | 最大帧数限制 |

### 高级选项

| 参数 | 说明 |
|------|------|
| `--resize WxH` | 缩放尺寸（如 1920x1080） |
| `--grayscale` | 转换为灰度图 |
| `--no-progress` | 不显示进度条 |
| `--verbose` | 显示详细输出 |
| `--info-only` | 仅显示视频信息 |

## 🎯 典型应用场景

- 📊 **数据分析**：从监控视频中定期采样
- 🎥 **视频剪辑**：提取关键帧用于预览
- 🤖 **机器学习**：准备训练数据集
- 📸 **内容创作**：制作GIF或缩略图
- 🔍 **安全监控**：定时抓取画面
- 🎓 **教学研究**：分析视频内容

## 🔧 支持的视频格式

- MP4 (.mp4)
- AVI (.avi)
- MOV (.mov)
- MKV (.mkv)
- FLV (.flv)
- WMV (.wmv)
- WebM (.webm)
- M4V (.m4v)

## 💡 提示与技巧

1. **默认输出路径**：
   - 不指定 `-o` 参数时，抽帧图片会自动保存在**视频文件同目录下的 `frames/` 文件夹**
   - 例如：处理 `/path/to/video.mp4` 时，图片默认保存到 `/path/to/frames/`
   - 如需自定义路径，请使用 `-o` 参数

2. **组合使用**：可以同时使用多个参数实现精确控制
   ```bash
   # 从30秒开始，持续20秒，每2秒抽1帧，最多抽8帧，输出为PNG
   python extract_video_frames.py video.mp4 \
       --start-time 30 --duration 20 --interval 2 --max-frames 8 -f png
   ```

2. **批量处理**：配合shell脚本处理多个视频
   ```bash
   for f in *.mp4; do
       python extract_video_frames.py "$f" --interval 5 -o "${f%.*}_frames"
   done
   ```

3. **质量与体积权衡**：
   - JPG质量85-95适合大多数场景
   - PNG无损但文件较大
   - 质量越低文件越小

4. **性能优化**：
   - 使用 `--count` 模式比逐帧读取更快
   - 指定合理的时间范围避免处理整个视频

## 🛠️ 技术栈

- Python 3.10+
- OpenCV (cv2) - 视频处理核心库
- NumPy - 数值计算优化

## 📄 许可证

MIT License

---

**作者**: AI Assistant  
**版本**: 1.0.0  
**更新日期**: 2025-05-05
