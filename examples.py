#!/usr/bin/env python3
"""
extract_video_frames 批量处理示例
演示如何批量处理多个视频文件
"""

import os
import sys
import glob
from pathlib import Path

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extract_video_frames import VideoFrameExtractor, ExtractConfig


def batch_extract_with_interval(video_dir: str = ".", interval: float = 5.0,
                                 output_base: str = "batch_output"):
    """
    批量提取：对目录下所有视频按固定间隔抽帧
    
    Args:
        video_dir: 视频文件所在目录
        interval: 时间间隔（秒）
        output_base: 输出基础目录
    """
    print("=" * 60)
    print("📦 批量模式：时间间隔抽帧")
    print(f"   目录: {video_dir}")
    print(f"   间隔: {interval}秒")
    print("=" * 60)

    # 查找所有支持的视频格式
    video_patterns = ['*.mp4', '*.avi', '*.mov', '*.mkv']
    video_files = []
    for pattern in video_patterns:
        video_files.extend(glob.glob(os.path.join(video_dir, pattern)))

    if not video_files:
        print("❌ 未找到任何视频文件")
        return

    print(f"\n找到 {len(video_files)} 个视频文件\n")

    for idx, video_path in enumerate(sorted(video_files), 1):
        video_name = Path(video_path).stem
        output_dir = os.path.join(output_base, video_name)

        print(f"[{idx}/{len(video_files)}] 处理: {Path(video_path).name}")
        print(f"   输出: {output_dir}")

        config = ExtractConfig(
            input_video=video_path,
            output_dir=output_dir,
            interval=interval,
            show_progress=True,
            verbose=False
        )

        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        if result['success']:
            print(f"   ✅ 完成: 抽取了{result['extracted_count']}帧\n")
        else:
            print(f"   ❌ 失败\n")

    print("\n" + "=" * 60)
    print(f"✅ 批量处理完成! 共处理 {len(video_files)} 个视频")
    print(f"   输出目录: {os.path.abspath(output_base)}")
    print("=" * 60)


def create_keyframe_summary(input_video: str, output_file: str = "keyframes_summary.md",
                            num_keyframes: int = 20):
    """
    创建视频关键帧摘要报告
    
    Args:
        input_video: 输入视频路径
        output_file: 输出的Markdown报告文件
        num_keyframes: 提取的关键帧数量
    """
    import time

    print("=" * 60)
    print("📝 生成关键帧摘要报告")
    print("=" * 60)

    output_dir = "keyframes_for_report"
    config = ExtractConfig(
        input_video=input_video,
        output_dir=output_dir,
        frame_count=num_keyframes,
        image_format='jpg',
        quality=90,
        show_progress=True
    )

    extractor = VideoFrameExtractor(config)
    result = extractor.extract()

    if not result['success']:
        print("❌ 关键帧提取失败")
        return

    # 获取视频信息
    info = extractor.video_info

    # 生成Markdown报告
    report_content = f"""# 视频关键帧摘要报告

**生成时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}

## 📹 视频信息

- **文件名**: {info.path}
- **分辨率**: {info.width}x{info.height}
- **帧率**: {info.fps:.2f} FPS
- **时长**: {info.duration:.2f}s ({VideoInfo.format_duration(info.duration)})
- **总帧数**: {info.total_frames}
- **编码格式**: {info.codec}

## 🖼️ 关键帧预览 (共{num_keyframes}帧)

"""

    for i, filepath in enumerate(result['files'], 1):
        filename = os.path.basename(filepath)
        timestamp_str = filename.split('_')[2].replace('s', '')
        try:
            timestamp = float(timestamp_str)
            time_str = f"{int(timestamp//60):02d}:{int(timestamp%60):02d}.{str(timestamp-int(timestamp))[2:]}"
        except:
            time_str = timestamp_str

        report_content += f"""
### 第{i}帧 ({time_str})

![Frame_{i}]({filepath})

- 文件: `{filename}`
- 路径: `{filepath}`
- 时间点: {time_str}

---

"""

    report_content += f"""
## 📊 统计信息

- 提取关键帧数: {result['extracted_count']}
- 输出格式: JPG
- 输出目录: `{output_dir}`
- 报告文件: `{output_file}`

---

*由 extract_video_frames 自动生成*
"""

    # 写入报告文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report_content)

    print(f"\n✅ 报告已生成:")
    print(f"   关键帧: {output_dir}/")
    print(f"   报告: {output_file}")


def demo_all_modes(input_video: str):
    """
    演示所有抽帧模式
    用于展示工具的全部功能
    """
    print("=" * 60)
    print("🎯 全功能演示模式")
    print("=" * 60)

    modes = [
        ("1_间隔模式", ExtractConfig(
            input_video=input_video,
            output_dir="demo_interval",
            interval=2.0,
            prefix="interval"
        )),
        ("2_时段模式", ExtractConfig(
            input_video=input_video,
            output_dir="demo_timerange",
            start_time=0.0,
            end_time=5.0,
            prefix="timerange"
        )),
        ("3_数量模式", ExtractConfig(
            input_video=input_video,
            output_dir="demo_count",
            frame_count=8,
            prefix="count"
        )),
        ("4_组合模式", ExtractConfig(
            input_video=input_video,
            output_dir="demo_combined",
            start_time=1.0,
            duration=4.0,
            interval=1.0,
            max_frames=4,
            prefix="combined"
        )),
        ("5_PNG高质量", ExtractConfig(
            input_video=input_video,
            output_dir="demo_png",
            count=5,
            image_format='png',
            quality=100,
            prefix="png_frame"
        )),
        ("6_缩放灰度", ExtractConfig(
            input_video=input_video,
            output_dir="demo_processed",
            count=5,
            resize=(320, 240),
            grayscale=True,
            prefix="processed",
            image_format='png'
        ))
    ]

    for name, config in modes:
        print(f"\n{'='*40}")
        print(f"▶️ {name}")
        print(f"{'='*40}")

        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        if result['success']:
            print(f"\n   ✅ 成功: {result['extracted_count']} 帧")
        else:
            print(f"\n   ❌ 失败")

    print("\n" + "=" * 60)
    print("🎉 演示完成！查看以下目录获取结果:")
    for name, _ in modes:
        print(f"   • demo_{name.split('_')[1]}/")
    print("=" * 60)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("""
extract_video_frames 高级示例脚本
=================================

用法:
  python3 examples.py <command> [args]

命令:
  batch              对当前目录的所有视频进行批量抽帧
  summary            为指定视频生成关键帧摘要报告
  demo               演示所有抽帧模式

示例:
  # 批量处理（默认每5秒一帧）:
  python3 examples.py batch

  # 批量处理（自定义间隔）:
  python3 examples.py batch --interval 3

  # 生成摘要报告:
  python3 examples.py summary video.mp4

  # 全功能演示:
  python3 examples.py demo video.mp4
        """)
        sys.exit(0)

    command = sys.argv[1]

    if command == "batch":
        interval = 5.0
        if "--interval" in sys.argv:
            idx = sys.argv.index("--interval") + 1
            if idx < len(sys.argv):
                interval = float(sys.argv[idx])
        batch_extract_with_interval(interval=interval)

    elif command == "summary":
        if len(sys.argv) < 3:
            print("❌ 请指定视频文件")
            print("用法: python3 examples.py summary <video.mp4>")
            sys.exit(1)
        create_keyframe_summary(sys.argv[2])

    elif command == "demo":
        if len(sys.argv) < 3:
            print("❌ 请指定视频文件")
            print("用法: python3 examples.py demo <video.mp4>")
            sys.exit(1)
        demo_all_modes(sys.argv[2])

    else:
        print(f"❌ 未知命令: {command}")
        sys.exit(1)
