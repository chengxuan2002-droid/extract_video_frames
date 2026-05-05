#!/usr/bin/env python3
"""
extract_video_frames - 视频抽帧工具
支持多维度抽帧：时间间隔、特定时段、特定时长、特定数量及组合模式
"""

import argparse
import cv2
import os
import sys
import time
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import math


class ExtractMode(Enum):
    """抽帧模式枚举"""
    INTERVAL = "interval"      # 时间间隔模式
    TIME_RANGE = "time_range"  # 特定时段模式
    DURATION = "duration"      # 特定时长模式
    COUNT = "count"            # 特定数量模式
    COMBINED = "combined"      # 组合模式


@dataclass
class VideoInfo:
    """视频信息数据类"""
    path: str
    fps: float
    total_frames: int
    duration: float  # 秒
    width: int
    height: int
    codec: str

    def __str__(self) -> str:
        return (f"视频信息:\n"
                f"  文件路径: {self.path}\n"
                f"  分辨率: {self.width}x{self.height}\n"
                f"  帧率: {self.fps:.2f} FPS\n"
                f"  总帧数: {self.total_frames}\n"
                f"  时长: {self.duration:.2f}秒 ({self.format_duration(self.duration)})\n"
                f"  编码格式: {self.codec}")

    @staticmethod
    def format_duration(seconds: float) -> str:
        """格式化时长显示"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"


@dataclass
class ExtractConfig:
    """抽帧配置数据类"""
    input_video: str
    output_dir: Optional[str] = None  # None表示使用默认逻辑（与视频同目录的frames文件夹）
    image_format: str = "jpg"
    image_quality: int = 95
    prefix: str = "frame"

    def get_resolved_output_dir(self) -> str:
        """
        解析最终的输出目录路径
        如果未指定 output_dir，则返回视频文件同目录下的 'frames' 文件夹
        """
        if self.output_dir is not None:
            return self.output_dir
        
        # 获取视频文件所在目录
        video_dir = os.path.dirname(os.path.abspath(self.input_video))
        # 返回视频目录下的 frames 文件夹
        return os.path.join(video_dir, 'frames')

    # 抽帧参数（支持多种模式组合）
    interval: Optional[float] = None       # 每隔N秒抽一帧
    start_time: Optional[float] = None     # 开始时间（秒）
    end_time: Optional[float] = None       # 结束时间（秒）
    duration: Optional[float] = None       # 持续时长（秒）
    frame_count: Optional[int] = None      # 总共抽取N帧
    max_frames: Optional[int] = None       # 最大帧数限制

    # 高级选项
    resize: Optional[Tuple[int, int]] = None  # 缩放尺寸 (width, height)
    grayscale: bool = False                    # 是否转为灰度图
    show_progress: bool = True                 # 显示进度条
    verbose: bool = False                      # 详细输出


class VideoFrameExtractor:
    """视频帧提取器核心类"""

    SUPPORTED_FORMATS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v'}
    IMAGE_FORMATS = {'jpg': '.jpeg', 'jpeg': '.jpeg', 'png': '.png', 'bmp': '.bmp', 'tiff': '.tiff'}

    def __init__(self, config: ExtractConfig):
        self.config = config
        self.video_info: Optional[VideoInfo] = None
        self.extracted_count = 0

    def get_video_info(self) -> VideoInfo:
        """
        获取视频文件详细信息（增强版：修复OpenCV属性读取不准确的bug）
        
        已知问题：
        - OpenCV的CAP_PROP_FRAME_COUNT对某些MP4/H264编码返回错误值
        - 本方法通过多重验证确保信息准确
        
        策略：
        1. 优先使用OpenCV属性
        2. 文件大小与帧数合理性检查
        3. 如检测异常，启用逐帧扫描或末帧定位验证
        4. 通过实际读取帧验证分辨率
        """
        if not os.path.exists(self.config.input_video):
            raise FileNotFoundError(f"视频文件不存在: {self.config.input_video}")

        cap = cv2.VideoCapture(self.config.input_video)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {self.config.input_video}")

        try:
            # 获取基本属性
            fps = cap.get(cv2.CAP_PROP_FPS)
            reported_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cv2.CAP_PROP_FRAME_HEIGHT)
            codec = cap.get(cv2.CAP_PROP_FOURCC)

            # 获取文件大小用于合理性判断
            file_size_mb = os.path.getsize(self.config.input_video) / (1024 * 1024)

            # ========== 关键修复：验证并纠正总帧数 ==========
            
            # 方法1：通过实际读取第一帧来验证分辨率是否正确
            ret, first_frame = cap.read()
            if ret and first_frame is not None:
                actual_height, actual_width = first_frame.shape[:2]
                # 如果OpenCV报告的尺寸与实际读取不符，以实际为准
                if actual_width != width or actual_height != height:
                    print(f"   ⚠️  检测到分辨率不一致，已自动修正:")
                    print(f"      报告值: {width}x{height}")
                    print(f"      实际值: {actual_width}x{actual_height}")
                    width = actual_width
                    height = actual_height
                
                # 重置到开头
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

            # 方法2：验证帧数的合理性并纠正
            total_frames = reported_frames
            
            # 合理性判断标准：
            # 1. 文件较大(>10MB)但帧数很少(<100) → 可疑
            # 2. 计算出的时长异常短(<3秒)且文件大 → 可疑
            estimated_duration = total_frames / fps if fps > 0 else 0
            is_frame_count_suspicious = (
                (file_size_mb > 10 and total_frames < 100) or  # 大文件但少帧
                (file_size_mb > 5 and estimated_duration < 3) or  # 时长过短
                (total_frames < 10)  # 帧数极少
            )

            if is_frame_count_suspicious:
                print(f"   ⚠️  检测到帧数可能不准确:")
                print(f"      OpenCV报告: {reported_frames} 帧")
                print(f"      文件大小: {file_size_mb:.1f} MB")
                print(f"      估算时长: {estimated_duration:.2f}s")
                
                # 启用备用方案：完全逐帧计数（最准确）
                total_frames = self._get_accurate_frame_count(cap, show_progress=True)

            # 计算最终时长
            if fps > 0 and total_frames > 0:
                duration = total_frames / fps
            else:
                duration = 0.0

            # 解码codec
            codec_str = "".join([chr((int(codec) >> 8 * i) & 0xFF) for i in range(4)])

            self.video_info = VideoInfo(
                path=self.config.input_video,
                fps=fps,
                total_frames=total_frames,
                duration=duration,
                width=width,
                height=height,
                codec=codec_str
            )
            return self.video_info
        finally:
            cap.release()

    def _get_accurate_frame_count(self, cap: Any, show_progress: bool = False) -> int:
        """
        准确获取视频总帧数的备用方法
        
        使用完全逐帧计数（最准确）
        对于大文件会显示进度提示
        
        Args:
            cap: 已打开的VideoCapture对象
            show_progress: 是否显示进度信息
            
        Returns:
            实际的总帧数
        """
        # 重置到开头
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        count = 0
        
        if show_progress:
            print(f"      📊 正在进行完整帧扫描...")
            start_time = time.time()
        
        while True:
            ret, _ = cap.read()
            if not ret:
                break
            count += 1
            
            # 每1000帧显示一次进度
            if show_progress and count % 1000 == 0:
                elapsed = time.time() - start_time
                speed = count / elapsed if elapsed > 0 else 0
                print(f"      ⏳ 已扫描 {count} 帧 ({speed:.0f} 帧/秒)...")
        
        if show_progress:
            elapsed = time.time() - start_time
            print(f"      ✅ 扫描完成: {count} 帧 (耗时 {elapsed:.1f}s)")
        
        return count

    def _count_all_frames_slow(self, cap: Any) -> int:
        """完全逐帧计数（最慢但最准确，仅在其他方法都失败时使用）"""
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        count = 0
        while True:
            ret, _ = cap.read()
            if not ret:
                break
            count += 1
        return count

    def validate_config(self) -> List[str]:
        """验证配置参数，返回警告/错误列表"""
        warnings = []
        config = self.config

        # 验证输入文件扩展名
        ext = Path(config.input_video).suffix.lower()
        if ext not in self.SUPPORTED_FORMATS:
            warnings.append(f"警告: 文件格式 '{ext}' 可能不被完全支持")

        # 验证图片格式
        if config.image_format.lower() not in self.IMAGE_FORMATS:
            warnings.append(f"错误: 不支持的图片格式 '{config.image_format}'")

        # 验证时间参数逻辑
        if config.start_time is not None and config.end_time is not None:
            if config.start_time >= config.end_time:
                warnings.append("错误: 开始时间必须小于结束时间")

        if config.start_time is not None and self.video_info:
            if config.start_time >= self.video_info.duration:
                warnings.append(f"错误: 开始时间 ({config.start_time}s) 超过视频总时长 ({self.video_info.duration:.2f}s)")

        if config.end_time is not None and self.video_info:
            if config.end_time > self.video_info.duration:
                warnings.append(f"警告: 结束时间 ({config.end_time}s) 超过视频总时长 ({self.video_info.duration:.2f}s)，将自动调整")

        # 验证帧数量
        if config.frame_count is not None and config.frame_count <= 0:
            warnings.append("错误: 帧数量必须大于0")

        # 验证间隔
        if config.interval is not None and config.interval <= 0:
            warnings.append("错误: 时间间隔必须大于0")

        return warnings

    def calculate_frame_indices(self) -> List[Tuple[int, float]]:
        """
        计算需要提取的帧索引列表
        返回: [(frame_index, timestamp), ...]
        """
        if not self.video_info:
            self.get_video_info()

        info = self.video_info
        config = self.config
        frames_to_extract: List[Tuple[int, float]] = []

        # 确定有效的时间范围
        start_frame = 0
        end_frame = info.total_frames - 1

        if config.start_time is not None:
            start_frame = min(int(config.start_time * info.fps), info.total_frames - 1)

        if config.end_time is not None:
            end_frame = min(int(config.end_time * info.fps), info.total_frames - 1)

        if config.duration is not None:
            # 如果指定了duration，从start_time开始计算end_time
            effective_end = start_frame + int(config.duration * info.fps)
            end_frame = min(effective_end, end_frame, info.total_frames - 1)

        # 根据不同模式计算帧索引
        has_interval = config.interval is not None
        has_count = config.frame_count is not None

        if has_interval and has_count:
            # 组合模式：间隔 + 数量限制
            interval_frames = int(config.interval * info.fps)
            current_frame = start_frame
            count = 0

            while current_frame <= end_frame and count < config.frame_count:
                timestamp = current_frame / info.fps
                frames_to_extract.append((current_frame, timestamp))
                current_frame += interval_frames
                count += 1

        elif has_interval:
            # 纯间隔模式
            interval_frames = int(config.interval * info.fps)
            current_frame = start_frame

            while current_frame <= end_frame:
                timestamp = current_frame / info.fps
                frames_to_extract.append((current_frame, timestamp))
                current_frame += interval_frames

        elif has_count:
            # 纯数量模式：均匀分布
            total_duration_frames = end_frame - start_frame + 1
            if config.frame_count == 1:
                # 只取一帧，取中间位置
                mid_frame = start_frame + total_duration_frames // 2
                timestamp = mid_frame / info.fps
                frames_to_extract.append((mid_frame, timestamp))
            else:
                # 均匀分布
                step = total_duration_frames / (config.frame_count - 1)
                for i in range(config.frame_count):
                    frame_idx = int(start_frame + i * step)
                    frame_idx = min(frame_idx, end_frame)
                    timestamp = frame_idx / info.fps
                    frames_to_extract.append((frame_idx, timestamp))

        else:
            # 无特殊参数，提取所有帧在指定范围内（或全部）
            for frame_idx in range(start_frame, end_frame + 1):
                timestamp = frame_idx / info.fps
                frames_to_extract.append((frame_idx, timestamp))

        # 应用最大帧数限制
        if config.max_frames is not None and len(frames_to_extract) > config.max_frames:
            frames_to_extract = frames_to_extract[:config.max_frames]

        return frames_to_extract

    def process_frame(self, frame: Any) -> Any:
        """处理单帧图像（缩放、灰度转换等）"""
        config = self.config

        # 缩放
        if config.resize:
            frame = cv2.resize(frame, config.resize, interpolation=cv2.INTER_AREA)

        # 转灰度
        if config.grayscale:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        return frame

    def save_frame(self, frame: Any, index: int, timestamp: float) -> str:
        """保存单帧到文件"""
        config = self.config
        ext = self.IMAGE_FORMATS.get(config.image_format.lower(), '.jpg')

        # 生成文件名：frame_0001_00.50s.jpg
        filename = f"{config.prefix}_{index:04d}_{timestamp:07.3f}s{ext}"
        
        # 使用解析后的输出目录
        resolved_output_dir = config.get_resolved_output_dir()
        filepath = os.path.join(resolved_output_dir, filename)

        # 根据格式设置保存参数
        save_params = []
        if config.image_format.lower() in ['jpg', 'jpeg']:
            save_params = [cv2.IMWRITE_JPEG_QUALITY, config.image_quality]
        elif config.image_format.lower() == 'png':
            save_params = [cv2.IMWRITE_PNG_COMPRESSION, 9 - (config.image_quality // 10)]

        cv2.imwrite(filepath, frame, save_params) if save_params else cv2.imwrite(filepath, frame)
        return filepath

    def extract(self) -> Dict[str, Any]:
        """
        执行帧提取主流程
        返回: 提取结果统计信息
        """
        print("=" * 60)
        print("🎬 extract_video_frames - 视频抽帧工具")
        print("=" * 60)

        # 获取视频信息
        self.get_video_info()
        print(f"\n{self.video_info}")

        # 验证配置
        warnings = self.validate_config()
        error_warnings = [w for w in warnings if w.startswith('错误')]
        regular_warnings = [w for w in warnings if w.startswith('警告')]

        if error_warnings:
            print("\n❌ 配置错误:")
            for w in error_warnings:
                print(f"   {w}")
            return {"success": False, "errors": error_warnings}

        if regular_warnings:
            print("\n⚠️  警告:")
            for w in regular_warnings:
                print(f"   {w}")

        # 创建输出目录（使用解析后的路径）
        resolved_output_dir = self.config.get_resolved_output_dir()
        os.makedirs(resolved_output_dir, exist_ok=True)

        # 计算要提取的帧
        frame_indices = self.calculate_frame_indices()
        total_to_extract = len(frame_indices)

        print(f"\n📋 提取配置:")
        print(f"   输出目录: {os.path.abspath(resolved_output_dir)}")
        print(f"   图片格式: {self.config.image_format.upper()}")
        print(f"   图片质量: {self.config.image_quality}")
        print(f"   计划抽取: {total_to_extract} 帧")

        if self.config.verbose:
            print(f"\n   详细参数:")
            print(f"     - 间隔: {self.config.interval}s" if self.config.interval else "")
            print(f"     - 时段: {self.config.start_time}s ~ {self.config.end_time}s" if (self.config.start_time or self.config.end_time) else "")
            print(f"     - 时长: {self.config.duration}s" if self.config.duration else "")
            print(f"     - 数量: {self.config.frame_count}帧" if self.config.frame_count else "")
            print(f"     - 最大帧数: {self.config.max_frames}" if self.config.max_frames else "")

        print(f"\n⏳ 开始提取帧...")

        # 打开视频并逐帧提取
        cap = cv2.VideoCapture(self.config.input_video)
        if not cap.isOpened():
            return {"success": False, "errors": ["无法重新打开视频文件"]}

        extracted_files: List[str] = []
        self.extracted_count = 0

        # 使用逐帧遍历方式，避免 cap.set() 在 H.264/H.265 等编码下
        # 只能定位到关键帧（I-frame）而导致后续帧重复的问题
        try:
            frame_iter = iter(frame_indices)
            target_frame, target_timestamp = next(frame_iter)

            current_frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # 检查当前帧是否是需要提取的目标帧
                if current_frame_idx == target_frame:
                    # 处理帧
                    processed_frame = self.process_frame(frame)

                    # 保存帧
                    filepath = self.save_frame(processed_frame, self.extracted_count + 1, target_timestamp)
                    extracted_files.append(filepath)
                    self.extracted_count += 1

                    # 显示进度
                    if self.config.show_progress:
                        progress = (self.extracted_count / total_to_extract) * 100
                        bar_length = 40
                        filled = int(bar_length * self.extracted_count // total_to_extract)
                        bar = '=' * filled + '-' * (bar_length - filled)
                        sys.stdout.write(f'\r   进度: [{bar}] {progress:5.1f}% ({self.extracted_count}/{total_to_extract})')
                        sys.stdout.flush()

                    # 移动到下一个目标帧
                    try:
                        target_frame, target_timestamp = next(frame_iter)
                    except StopIteration:
                        # 所有目标帧已提取完毕
                        break

                current_frame_idx += 1

                # 安全保护：如果已经超过最后一个目标帧很多帧，提前退出
                if target_frame and current_frame_idx > target_frame + 1000:
                    break

        except KeyboardInterrupt:
            print(f"\n\n⚠️  用户中断，已提取 {self.extracted_count} 帧")
        finally:
            cap.release()

        print(f"\n\n✅ 提取完成!")
        print(f"   成功提取: {self.extracted_count} 帧")
        
        # 使用解析后的输出目录路径
        final_output_dir = os.path.abspath(self.config.get_resolved_output_dir())
        print(f"   输出目录: {final_output_dir}")

        if self.config.verbose and extracted_files:
            print(f"\n   文件列表:")
            for f in extracted_files[:10]:  # 最多显示前10个
                print(f"     • {os.path.basename(f)}")
            if len(extracted_files) > 10:
                print(f"     ... 还有 {len(extracted_files) - 10} 个文件")

        return {
            "success": True,
            "extracted_count": self.extracted_count,
            "output_dir": final_output_dir,
            "files": extracted_files,
            "video_info": self.video_info.__dict__ if self.video_info else None
        }


def create_argument_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog='extract_video_frames',
        description='🎬 从视频中抽取任意需求的图片帧 - 支持多种维度和组合模式',
        epilog='''使用示例:
  # 每5秒抽取一帧
  python extract_video_frames.py video.mp4 --interval 5

  # 在30-60秒时段内均匀抽取20帧
  python extract_video_frames.py video.mp4 --start-time 30 --end-time 60 --count 20

  # 从第10秒开始，持续15秒，每2秒抽一帧，最多抽50帧
  python extract_video_frames.py video.mp4 --start-time 10 --duration 15 --interval 2 --max-frames 50

  # 抽取整个视频的所有帧，输出为PNG格式
  python extract_video_frames.py video.mp4 --format png

  # 自定义输出目录和文件名前缀
  python extract_video_frames.py video.mp4 -o ./output -p screenshot --interval 3
        ''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # 必需参数
    parser.add_argument(
        'input_video',
        help='输入视频文件路径 (支持 mp4, avi, mov, mkv, flv, wmv, webm, m4v)'
    )

    # 可选：输出相关
    output_group = parser.add_argument_group('输出选项')
    output_group.add_argument(
        '-o', '--output-dir',
        default=None,
        help='输出目录路径 (默认: 视频文件同目录下的 frames 文件夹)'
    )
    output_group.add_argument(
        '-f', '--format',
        choices=['jpg', 'jpeg', 'png', 'bmp', 'tiff'],
        default='jpg',
        help='输出图片格式 (默认: jpg)'
    )
    output_group.add_argument(
        '-q', '--quality',
        type=int,
        default=95,
        metavar='1-100',
        help='图片质量 1-100 (默认: 95)'
    )
    output_group.add_argument(
        '-p', '--prefix',
        default='frame',
        help='输出文件名前缀 (默认: frame)'
    )

    # 可选：抽帧模式参数
    mode_group = parser.add_argument_group('抽帧模式 (可组合使用)')
    mode_group.add_argument(
        '-i', '--interval',
        type=float,
        metavar='SECONDS',
        help='每隔 N 秒抽取一帧'
    )
    mode_group.add_argument(
        '--start-time',
        type=float,
        metavar='SECONDS',
        help='起始时间点 (秒)，从此刻开始抽取'
    )
    mode_group.add_argument(
        '--end-time',
        type=float,
        metavar='SECONDS',
        help='结束时间点 (秒)，到此时刻停止'
    )
    mode_group.add_argument(
        '-d', '--duration',
        type=float,
        metavar='SECONDS',
        help='持续时长 (秒)，从 start-time 开始计算'
    )
    mode_group.add_argument(
        '-c', '--count',
        type=int,
        metavar='N',
        help='总共抽取 N 帧 (在指定时间段内均匀分布)'
    )
    mode_group.add_argument(
        '--max-frames',
        type=int,
        metavar='N',
        help='最大帧数限制'
    )

    # 可选：高级选项
    advanced_group = parser.add_argument_group('高级选项')
    advanced_group.add_argument(
        '--resize',
        type=str,
        metavar='WxH',
        help='缩放尺寸，例如: 1920x1080, 1280x720'
    )
    advanced_group.add_argument(
        '--grayscale',
        action='store_true',
        help='转换为灰度图'
    )
    advanced_group.add_argument(
        '--no-progress',
        action='store_true',
        help='不显示进度条'
    )
    advanced_group.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='显示详细输出信息'
    )
    advanced_group.add_argument(
        '--info-only',
        action='store_true',
        help='仅显示视频信息，不进行抽帧'
    )

    return parser


def parse_resize_value(resize_str: str) -> Tuple[int, int]:
    """解析缩放尺寸字符串"""
    try:
        parts = resize_str.lower().split('x')
        if len(parts) != 2:
            raise ValueError()
        return (int(parts[0]), int(parts[1]))
    except (ValueError, IndexError):
        raise argparse.ArgumentTypeError(f"无效的尺寸格式: {resize_str}，请使用 WxH 格式，例如: 1920x1080")


def main():
    """主函数"""
    parser = create_argument_parser()
    args = parser.parse_args()

    # 解析缩放参数
    resize = None
    if args.resize:
        resize = parse_resize_value(args.resize)

    # 创建配置
    config = ExtractConfig(
        input_video=args.input_video,
        output_dir=args.output_dir,
        image_format=args.format,
        image_quality=max(1, min(100, args.quality)),  # 限制在1-100范围
        prefix=args.prefix,
        interval=args.interval,
        start_time=args.start_time,
        end_time=args.end_time,
        duration=args.duration,
        frame_count=args.count,
        max_frames=args.max_frames,
        resize=resize,
        grayscale=args.grayscale,
        show_progress=not args.no_progress,
        verbose=args.verbose
    )

    # 创建提取器并执行
    extractor = VideoFrameExtractor(config)

    # 如果只是查看信息
    if args.info_only:
        video_info = extractor.get_video_info()
        print(video_info)
        return 0

    # 执行提取
    result = extractor.extract()

    return 0 if result['success'] else 1


if __name__ == '__main__':
    sys.exit(main())
