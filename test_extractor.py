#!/usr/bin/env python3
"""
extract_video_frames 测试套件
验证所有抽帧模式的功能正确性
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extract_video_frames import (
    VideoFrameExtractor,
    ExtractConfig,
    ExtractMode,
    VideoInfo
)


class TestVideoFrameExtractor:
    """视频抽帧器测试类"""

    def __init__(self):
        self.test_video_path = None
        self.test_dir = None
        self.passed = 0
        self.failed = 0
        self.total_tests = 0

    def setup(self):
        """创建测试环境"""
        print("=" * 60)
        print("🧪 初始化测试环境...")
        print("=" * 60)

        # 创建临时目录
        self.test_dir = tempfile.mkdtemp(prefix="test_extract_frames_")
        print(f"   测试目录: {self.test_dir}")

        # 生成测试视频
        self.test_video_path = os.path.join(self.test_dir, "test_video.mp4")
        self.create_test_video(self.test_video_path, duration=10, fps=30, width=640, height=480)

        print(f"   测试视频: {self.test_video_path}")
        print("   ✅ 环境准备完成\n")

    def create_test_video(self, path: str, duration: float = 10, fps: float = 30,
                          width: int = 640, height: int = 480) -> str:
        """
        使用OpenCV创建简单的测试视频
        生成一个带渐变色块的测试视频，便于验证
        """
        import cv2
        import numpy as np

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(path, fourcc, fps, (width, height))

        total_frames = int(duration * fps)
        for i in range(total_frames):
            # 创建渐变背景
            progress = i / total_frames
            frame = np.zeros((height, width, 3), dtype=np.uint8)

            # 添加颜色渐变
            frame[:, :, 0] = int(255 * progress)           # B channel
            frame[:, :, 1] = int(255 * (1 - progress))     # G channel
            frame[:, :, 2] = 128                            # R channel

            # 在中心绘制圆形（位置随时间变化）
            cx = int(width / 2 + (width / 4) * math.sin(2 * math.pi * progress))
            cy = int(height / 2 + (height / 4) * math.cos(2 * math.pi * progress))
            cv2.circle(frame, (cx, cy), 50, (255, 255, 255), -1)

            # 绘制帧号文字
            cv2.putText(frame, f"Frame {i}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

            out.write(frame)

        out.release()
        return path

    def run_all_tests(self):
        """运行所有测试用例"""
        print("\n" + "=" * 60)
        print("🚀 开始运行测试套件")
        print("=" * 60 + "\n")

        tests = [
            ("测试1: 视频信息获取", self.test_get_video_info),
            ("测试2: 时间间隔模式", self.test_interval_mode),
            ("测试3: 特定时段模式", self.test_time_range_mode),
            ("测试4: 特定时长模式", self.test_duration_mode),
            ("测试5: 特定数量模式", self.test_count_mode),
            ("测试6: 组合模式（间隔+数量）", self.test_combined_interval_count),
            ("测试7: 组合模式（间隔+最大帧数）", self.test_combined_interval_maxframes),
            ("测试8: 输出格式PNG", self.test_output_format_png),
            ("测试9: 缩放功能", self.test_resize_functionality),
            ("测试10: 灰度转换", self.test_grayscale_functionality),
            ("测试11: 参数验证", self.test_parameter_validation),
            ("测试12: 仅查看信息模式", self.test_info_only_mode),
            ("测试13: 帧内容去重验证（核心bug回归测试）", self.test_no_duplicate_frames),
        ]

        for test_name, test_func in tests:
            try:
                self.total_tests += 1
                print(f"\n▶️ {test_name}")
                print("-" * 40)
                test_func()
                self.passed += 1
                print(f"   ✅ 通过\n")
            except Exception as e:
                self.failed += 1
                print(f"   ❌ 失败: {e}\n")

        # 输出测试结果汇总
        self.print_summary()

    def test_get_video_info(self):
        """测试视频信息获取功能"""
        config = ExtractConfig(input_video=self.test_video_path)
        extractor = VideoFrameExtractor(config)

        info = extractor.get_video_info()

        assert info is not None, "视频信息不应为空"
        assert info.fps == 30, f"FPS应为30，实际为{info.fps}"
        assert info.width == 640, f"宽度应为640，实际为{info.width}"
        assert info.height == 480, f"高度应为480，实际为{info.height}"
        assert info.duration >= 9.9, f"时长应约10秒，实际为{info.duration}"
        assert info.total_frames >= 299, f"总帧数应约300，实际为{info.total_frames}"

        print(f"   获取到信息: FPS={info.fps}, 尺寸={info.width}x{info.height}, "
              f"时长={info.duration:.2f}s, 总帧数={info.total_frames}")

    def test_interval_mode(self):
        """测试时间间隔模式：每2秒抽取一帧"""
        output_dir = os.path.join(self.test_dir, "test_interval")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            interval=2.0,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        assert result['extracted_count'] >= 5, f"应至少抽取5帧（10秒/2秒），实际为{result['extracted_count']}"

        # 验证输出文件存在
        assert len(result['files']) > 0, "应有输出文件"
        for f in result['files']:
            assert os.path.exists(f), f"文件不存在: {f}"

        print(f"   抽取了 {result['extracted_count']} 帧")

    def test_time_range_mode(self):
        """测试特定时段模式：在3-7秒内抽取"""
        output_dir = os.path.join(self.test_dir, "test_timerange")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            start_time=3.0,
            end_time=7.0,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"

        # 3-7秒范围，30fps下约有120帧
        # 由于没有指定interval，会抽取该范围内的所有帧
        assert result['extracted_count'] > 100, f"应抽取大量帧，实际为{result['extracted_count']}"

        print(f"   在3-7秒内抽取了 {result['extracted_count']} 帧")

    def test_duration_mode(self):
        """测试特定时长模式：从第2秒开始持续3秒"""
        output_dir = os.path.join(self.test_dir, "test_duration")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            start_time=2.0,
            duration=3.0,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        # 2-5秒范围，30fps下约90帧
        assert result['extracted_count'] > 80, f"应抽取约90帧，实际为{result['extracted_count']}"

        print(f"   从第2秒持续3秒，抽取了 {result['extracted_count']} 帧")

    def test_count_mode(self):
        """测试特定数量模式：均匀抽取15帧"""
        output_dir = os.path.join(self.test_dir, "test_count")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            frame_count=15,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        assert result['extracted_count'] == 15, f"应恰好抽取15帧，实际为{result['extracted_count']}"

        print(f"   均匀抽取了 {result['extracted_count']} 帧")

    def test_combined_interval_count(self):
        """测试组合模式：每2秒一帧，最多8帧"""
        output_dir = os.path.join(self.test_dir, "test_combined_1")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            interval=2.0,
            frame_count=8,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        assert result['extracted_count'] <= 8, f"应不超过8帧，实际为{result['extracted_count']}"

        print(f"   组合模式（间隔+数量限制）：抽取了 {result['extracted_count']} 帧")

    def test_combined_interval_maxframes(self):
        """测试组合模式：每1秒一帧，使用max-frames限制"""
        output_dir = os.path.join(self.test_dir, "test_combined_2")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            interval=1.0,
            max_frames=6,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        assert result['extracted_count'] <= 6, f"应不超过6帧，实际为{result['extracted_count']}"

        print(f"   组合模式（间隔+max-frames）：抽取了 {result['extracted_count']} 帧")

    def test_output_format_png(self):
        """测试PNG格式输出"""
        output_dir = os.path.join(self.test_dir, "test_png")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            image_format='png',
            frame_count=5,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        assert len(result['files']) == 5, "应输出5个文件"

        # 验证文件扩展名是.png
        for f in result['files']:
            assert f.endswith('.png'), f"文件应为PNG格式: {f}"

        print(f"   成功输出 {len(result['files'])} 个PNG文件")

    def test_resize_functionality(self):
        """测试缩放功能：缩放到320x240"""
        import cv2
        output_dir = os.path.join(self.test_dir, "test_resize")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            resize=(320, 240),
            frame_count=3,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"

        # 验证图片尺寸
        for f in result['files']:
            img = cv2.imread(f)
            assert img.shape[:2] == (240, 320), f"图片尺寸应为320x240，实际为{img.shape[:2]}"

        print(f"   成功缩放到320x240，共{len(result['files'])}张图片")

    def test_grayscale_functionality(self):
        """测试灰度转换功能"""
        import cv2
        import numpy as np
        output_dir = os.path.join(self.test_dir, "test_grayscale")
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            grayscale=True,
            frame_count=3,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"

        # 验证图片是灰度图（R=G=B，即所有通道值相同）
        for f in result['files']:
            img = cv2.imread(f)
            # OpenCV保存时会将灰度图转为BGR格式，但每个通道的值应该相同
            if len(img.shape) == 3:
                b, g, r = cv2.split(img)
                # 检查三个通道是否几乎相同（考虑压缩误差）
                assert np.allclose(b, g, atol=5) and np.allclose(g, r, atol=5), \
                    f"图片应为灰度图（R=G=B），但通道值差异过大: {f}"

        print(f"   成功转换为灰度图，共{len(result['files'])}张图片")

    def test_parameter_validation(self):
        """测试参数验证功能"""
        # 测试无效的开始时间
        config1 = ExtractConfig(
            input_video=self.test_video_path,
            start_time=99999.0,
            show_progress=False
        )
        extractor1 = VideoFrameExtractor(config1)
        # 需要先获取video_info才能验证时间范围
        _ = extractor1.get_video_info()
        warnings1 = extractor1.validate_config()
        assert any('错误' in w for w in warnings1), f"应检测到时间超出范围的错误，实际warnings: {warnings1}"

        # 测试无效的帧数
        config2 = ExtractConfig(
            input_video=self.test_video_path,
            frame_count=-5,
            show_progress=False
        )
        extractor2 = VideoFrameExtractor(config2)
        warnings2 = extractor2.validate_config()
        assert any('错误' in w for w in warnings2), f"应检测到负数帧数的错误，实际warnings: {warnings2}"

        print("   参数验证正常工作，能检测出错误配置")

    def test_info_only_mode(self):
        """测试仅查看信息模式（不实际抽帧）"""
        config = ExtractConfig(
            input_video=self.test_video_path,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)

        info = extractor.get_video_info()
        assert info is not None, "应能获取视频信息"
        assert not os.path.exists(os.path.join("frames")), "不应创建输出目录"

        print(f"   成功获取视频信息而不进行抽帧")
        print(f"   信息: {info}")

    def test_no_duplicate_frames(self):
        """
        核心bug回归测试：验证抽取的帧内容不重复
        修复问题：H.264/H.265编码视频中，cap.set()只能定位到关键帧，
        导致后续抽取的帧都是同一张图片
        """
        import cv2
        import numpy as np

        output_dir = os.path.join(self.test_dir, "test_no_duplicate")
        # 使用count模式均匀抽取20帧（覆盖整个10秒视频）
        config = ExtractConfig(
            input_video=self.test_video_path,
            output_dir=output_dir,
            frame_count=20,
            show_progress=False
        )
        extractor = VideoFrameExtractor(config)
        result = extractor.extract()

        assert result['success'], "提取应该成功"
        assert result['extracted_count'] == 20, f"应抽取20帧，实际为{result['extracted_count']}"

        # 读取所有抽取的图片并比较内容
        frames = []
        for f in result['files']:
            img = cv2.imread(f)
            assert img is not None, f"无法读取图片: {f}"
            frames.append(img)

        # 验证相邻帧之间有明显差异（因为测试视频有渐变色）
        duplicate_count = 0
        for i in range(1, len(frames)):
            diff = cv2.absdiff(frames[i-1], frames[i])
            diff_mean = np.mean(diff)
            if diff_mean < 5:  # 差异极小视为重复
                duplicate_count += 1

        assert duplicate_count == 0, \
            f"发现{duplicate_count}对重复帧！帧内容几乎相同，说明seek定位不准确"

        print(f"   ✅ 抽取的{len(frames)}帧全部互不相同（无重复帧）")
        print(f"   相邻帧平均差异验证通过")

    def print_summary(self):
        """打印测试结果汇总"""
        print("\n" + "=" * 60)
        print("📊 测试结果汇总")
        print("=" * 60)
        print(f"   总测试数: {self.total_tests}")
        print(f"   ✅ 通过:   {self.passed}")
        print(f"   ❌ 失败:   {self.failed}")
        print(f"   通过率:   {(self.passed/self.total_tests*100):.1f}%")
        print("=" * 60)

        # 清理临时文件
        if self.test_dir and os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
            print(f"\n   🧹 已清理测试目录: {self.test_dir}")


def main():
    """运行测试"""
    tester = TestVideoFrameExtractor()

    try:
        tester.setup()
        tester.run_all_tests()
    except Exception as e:
        print(f"\n❌ 测试运行出错: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0 if tester.failed == 0 else 1


if __name__ == '__main__':
    # 需要导入math用于测试视频生成
    import math
    sys.exit(main())
