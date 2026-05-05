#!/bin/bash
# ============================================
# extract_video_frames 快速启动脚本
# ============================================
# 用法: ./quick_start.sh [视频文件路径]
# 示例: ./quick_start.sh my_video.mp4
# ============================================

set -e

echo "============================================="
echo "  🎬 视频抽帧工具 - 快速启动"
echo "============================================="
echo ""

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Python版本
check_python() {
    echo -e "${YELLOW}[1/4]${NC} 检查Python环境..."
    if command -v python3 &> /dev/null; then
        python_version=$(python3 --version | cut -d' ' -f2)
        echo -e "${GREEN}✓ Python版本: $python_version${NC}"
        return 0
    else
        echo -e "${RED}✗ 未找到Python3，请先安装Python 3.10+${NC}"
        exit 1
    fi
}

# 安装依赖
install_deps() {
    echo ""
    echo -e "${YELLOW}[2/4]${NC} 检查并安装依赖..."
    if python3 -c "import cv2" 2>/dev/null && python3 -c "import numpy" 2>/dev/null; then
        echo -e "${GREEN}✓ 依赖已安装${NC}"
    else
        echo "正在安装依赖（opencv-python, numpy）..."
        pip3 install opencv-python-headless numpy --quiet
        echo -e "${GREEN}✓ 依赖安装完成${NC}"
    fi
}

# 运行测试
run_tests() {
    echo ""
    echo -e "${YELLOW}[3/4]${NC} 运行测试套件..."
    if [ -f "test_extractor.py" ]; then
        python3 test_extractor.py
        echo -e "${GREEN}✓ 测试完成${NC}"
    else
        echo -e "${YELLOW}⚠ 未找到测试文件，跳过测试${NC}"
    fi
}

# 使用示例或处理视频
demo_or_process() {
    echo ""
    echo -e "${YELLOW}[4/4]${NC} 准备使用..."
    
    if [ -n "$1" ] && [ -f "$1" ]; then
        # 处理提供的视频文件
        echo -e "${GREEN}✓ 找到视频文件: $1${NC}"
        echo ""
        echo "---------------------------------------------"
        echo "  🎯 常用命令示例"
        echo "---------------------------------------------"
        echo ""
        echo "# 1. 仅查看视频信息:"
        echo "   python3 extract_video_frames.py $1 --info-only"
        echo ""
        echo "# 2. 每5秒抽取一帧:"
        echo "   python3 extract_video_frames.py $1 --interval 5"
        echo ""
        echo "# 3. 在特定时段抽取10帧:"
        echo "   python3 extract_video_frames.py \$1 --start-time 0 --end-time 30 --count 10"
        echo ""
        echo "# 4. 自定义输出目录和格式:"
        echo "   python3 extract_video_frames.py $1 -i 3 -o output_frames -f png"
        echo ""
        echo "---------------------------------------------"
        echo ""
        read -p "是否现在查看视频信息？(y/n): " choice
        if [[ "$choice" == "y" || "$choice" == "Y" ]]; then
            python3 extract_video_frames.py "$1" --info-only
        fi
    else
        # 显示帮助信息
        echo -e "${YELLOW}提示: 可提供视频文件路径作为参数${NC}"
        echo "用法: ./quick_start.sh <video_file>"
        echo ""
        echo "查看完整帮助: python3 extract_video_frames.py --help"
    fi
}

# 主流程
main() {
    check_python
    install_deps
    
    if [ "$1" == "--test-only" ]; then
        run_tests
    elif [ "$1" == "--install-only" ]; then
        echo "安装完成！"
    else
        run_tests
        demo_or_process "$1"
    fi
    
    echo ""
    echo "============================================="
    echo -e "  ${GREEN}🎉 准备就绪！开始使用吧~${NC}"
    echo "============================================="
    echo ""
    echo "快速上手:"
    echo "  python3 extract_video_frames.py your_video.mp4 --interval 5"
    echo ""
    echo "查看帮助:"
    echo "  python3 extract_video_frames.py --help"
    echo "============================================="
}

# 执行主函数
main "$@"
