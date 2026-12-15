#!/usr/bin/env python3
"""
Z轴高度测量与通信客户端 (v6.0 - Z-Only精简版)
================================================
功能: 基于 Intel RealSense D435 的 Z 轴高度提取,
     通过 TCP 发送至 2D 视觉服务端或机械臂控制端。
精简: [v6.0] 仅测量/标定/发送 Z 轴高度, UI 大幅简化
     P_base = T_base_end * T_end_cam * P_cam
架构: PyQt5 GUI + 多线程 (相机线程 + TCP通信线程)
作者: Automation Engineer
=========================================================
"""

import sys
import os
import json 
import time
import socket
import threading
from datetime import datetime
from enum import Enum
from queue import Queue, Empty

import numpy as np
import cv2

# --- PyQt5 ---
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QDialog, QLabel, QPushButton,
    QRadioButton, QButtonGroup, QLineEdit, QTextEdit, QVBoxLayout,
    QHBoxLayout, QGridLayout, QGroupBox, QSplitter, QSizePolicy,
    QDoubleSpinBox, QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt5.QtCore import (
    Qt, QThread, QTimer, pyqtSignal, pyqtSlot
)
from PyQt5.QtGui import QImage, QPixmap, QFont, QColor, QPainter

# --- RealSense ---
try:
    import pyrealsense2 as rs
    REALSENSE_AVAILABLE = True
except ImportError:
    REALSENSE_AVAILABLE = False

# ============================================================================
# 全局常量
# ============================================================================
DEFAULT_2D_VISION_IP = "192.168.5.11"
DEFAULT_2D_VISION_PORT = 4001
DEFAULT_ROBOT_IP = "192.168.5.1"
DEFAULT_ROBOT_CONTROL_PORT = 29999   # Dashboard + 运动指令 (MovJ, GetPose 等)
DEFAULT_ROBOT_FEEDBACK_PORT = 30004  # 状态反馈端口
DEFAULT_ROBOT_PORT = 30004           # [兼容] Tab1坐标发送默认端口

CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
CAMERA_FPS = 30

DEPTH_COLORMAP = cv2.COLORMAP_JET

# --- 深度抗噪参数 ---
ROI_HALF = 4                # ROI 半边长 (px), 9x9 区域中位数滤波
FILTER_SMOOTH_ALPHA = 0.5   # 空间滤波器平滑系数
FILTER_SMOOTH_DELTA = 20    # 空间滤波器边缘保持阈值
FILTER_PERSISTENCE = 2      # 时域滤波器历史帧索引数

# --- 全局观测位姿 (拍照位) 默认值 ---
# 任务书要求: 写死一个"抬高、能俯视整个桌面"的观测位姿。
# 系统启动后机械臂先开到这个位姿, 在此位姿下触发 D435 测量物块 Z 高度。
# 实际值从 config.json 读取 (observe_pose), 也可在 UI 上修改保存, 此处仅作默认值。
DEFAULT_OBSERVE_POSE = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

# --- TCP 工具偏置 (吸盘物理长度) 默认值 ---
# 吸盘从法兰盘沿法兰 Z 轴负方向伸出的长度 (mm)。
#   - 若已在机械臂端 SetTool 设置好吸盘长度: 保持 0.0, GetPose 返回的就是 TCP 位姿。
#   - 若 GetPose 返回的是法兰位姿 (tool=0): 填吸盘实际长度, 代码会做向量补偿。
# 实际值从 config.json 读取 (tcp_length_mm), 此处仅作默认值。
DEFAULT_TCP_LENGTH_MM = 55

# --- Z 轴线性映射参数默认值 (实测标定) ---
# 映射后高度唯一使用: Target_Z = k * Vision_Z + b (Vision_Z = 相机原始深度)
Z_MAP_K_DEFAULT = -1.164   # 斜率 k, 范围 [-100.0, 100.0]
Z_MAP_B_DEFAULT = 470.71   # 截距 b (mm), 范围 [-2000.0, 2000.0]

# ============================================================================
# 日志工具
# ============================================================================
def timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")

# ============================================================================
# 相机工作线程
# ============================================================================
class CameraWorker(QThread):
    """RealSense D435 相机采集线程"""

    frame_rgb_ready = pyqtSignal(np.ndarray)       # RGB 帧
    frame_depth_ready = pyqtSignal(np.ndarray)      # 深度伪彩色帧
    depth_data_ready = pyqtSignal(np.ndarray)       # 原始深度数据 (米)
    depth_intrinsics_ready = pyqtSignal(object)     # 深度内参
    camera_status = pyqtSignal(bool)                # 相机是否就绪
    log_message = pyqtSignal(str)                   # 日志信号

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self.depth_frame: np.ndarray | None = None
        self.color_frame: np.ndarray | None = None   # [v5.0] 缓存最新彩色帧
        self.depth_intrinsics: rs.intrinsics | None = None
        self._intrinsics_sent = False

        # --- [v5.1] 深度后处理滤波器 (工业级抗噪) ---
        self._spatial_filter = rs.spatial_filter()
        self._spatial_filter.set_option(rs.option.filter_smooth_alpha, FILTER_SMOOTH_ALPHA)
        self._spatial_filter.set_option(rs.option.filter_smooth_delta, FILTER_SMOOTH_DELTA)

        self._temporal_filter = rs.temporal_filter()
        self._temporal_filter.set_option(rs.option.filter_smooth_alpha, FILTER_SMOOTH_ALPHA)
        self._temporal_filter.set_option(rs.option.filter_smooth_delta, FILTER_SMOOTH_DELTA)
        self._temporal_filter.set_option(rs.option.holes_fill, FILTER_PERSISTENCE)  # type: ignore[arg-type]

        self._hole_filling_filter = rs.hole_filling_filter()

    def stop(self):
        self._running = False
        self.wait(3000)

    def run(self):
        self._running = True
        if not REALSENSE_AVAILABLE:
            self.log_message.emit("[{}] [Camera] pyrealsense2 未安装, 相机不可用".format(timestamp()))
            self.camera_status.emit(False)
            return

        try:
            pipeline = rs.pipeline()
            config = rs.config()
            config.enable_stream(rs.stream.depth, CAMERA_WIDTH, CAMERA_HEIGHT,
                                 rs.format.z16, CAMERA_FPS)
            config.enable_stream(rs.stream.color, CAMERA_WIDTH, CAMERA_HEIGHT,
                                 rs.format.bgr8, CAMERA_FPS)

            profile = pipeline.start(config)
            self.log_message.emit("[{}] [Camera] D435 相机启动成功".format(timestamp()))

            depth_sensor = profile.get_device().first_depth_sensor()
            depth_scale = depth_sensor.get_depth_scale()

            align_to_color = rs.align(rs.stream.color)

            self.camera_status.emit(True)

            while self._running:
                frames = pipeline.wait_for_frames(timeout_ms=1000)
                if not frames:
                    continue

                aligned_frames = align_to_color.process(frames)
                depth_frame = aligned_frames.get_depth_frame()
                color_frame = aligned_frames.get_color_frame()

                if not depth_frame or not color_frame:
                    continue

                # --- [v5.1] 后处理滤波器链: 空间 → 时域 → 孔洞填充 ---
                depth_frame = self._spatial_filter.process(depth_frame)
                depth_frame = self._temporal_filter.process(depth_frame)
                depth_frame = self._hole_filling_filter.process(depth_frame)

                # 深度内参 (仅发送一次)
                if not self._intrinsics_sent:
                    self.depth_intrinsics = depth_frame.profile.as_video_stream_profile().intrinsics
                    self.depth_intrinsics_ready.emit(self.depth_intrinsics)
                    self._intrinsics_sent = True

                color_image = np.asanyarray(color_frame.get_data())
                self.color_frame = color_image  # [v5.0] 缓存
                self.depth_frame = np.asanyarray(depth_frame.get_data())

                depth_colormap = cv2.applyColorMap(
                    cv2.convertScaleAbs(self.depth_frame, alpha=0.03),
                    DEPTH_COLORMAP
                )

                depth_in_meters = self.depth_frame.astype(float) * depth_scale
                self.depth_data_ready.emit(depth_in_meters)

                self.frame_rgb_ready.emit(color_image)
                self.frame_depth_ready.emit(depth_colormap)

        except Exception as e:
            self.log_message.emit("[{}] [Camera] 相机异常: {}".format(timestamp(), str(e)))
            self.camera_status.emit(False)
        finally:
            try:
                pipeline.stop()
            except Exception:
                pass
            self.log_message.emit("[{}] [Camera] 相机已停止".format(timestamp()))

# ============================================================================
# TCP 客户端工作线程
# ============================================================================
class TcpCommand(Enum):
    CONNECT = 1
    DISCONNECT = 2
    SEND = 3
    STOP = 4

class TcpClientWorker(QThread):
    """TCP 客户端通信线程"""

    connection_changed = pyqtSignal(bool, str)
    log_message = pyqtSignal(str)
    data_sent_result = pyqtSignal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cmd_queue: Queue = Queue()
        self._socket: socket.socket | None = None
        self._running = False
        self._target_name = ""
        self._auto_reconnect = False
        self._reconnect_interval = 3

    def connect_to(self, ip: str, port: int, target_name: str):
        self._target_name = target_name
        self._auto_reconnect = True
        self._cmd_queue.put((TcpCommand.CONNECT, ip, port, target_name))

    def disconnect(self):
        self._auto_reconnect = False
        self._cmd_queue.put((TcpCommand.DISCONNECT,))

    def send_coordinate(self, z: float):
        """发送Z轴高度数据: Z (mm)"""
        self._cmd_queue.put((TcpCommand.SEND, z))

    def stop(self):
        self._running = False
        self._auto_reconnect = False
        self._cmd_queue.put((TcpCommand.STOP,))
        self.wait(3000)

    def _do_connect(self, ip: str, port: int) -> bool:
        try:
            if self._socket:
                try:
                    self._socket.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                self._socket.close()
                self._socket = None

            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.settimeout(5)
            self._socket.connect((ip, port))
            self._socket.settimeout(None)
            return True
        except Exception as e:
            self.log_message.emit(
                "[{}] [TCP Client] 连接失败 ({}:{}): {}".format(
                    timestamp(), ip, port, str(e)
                )
            )
            return False

    def run(self):
        self._running = True
        current_ip = ""
        current_port = 0

        while self._running:
            try:
                cmd = self._cmd_queue.get(timeout=0.5)
            except Empty:
                continue

            cmd_type = cmd[0]

            if cmd_type == TcpCommand.STOP:
                break

            elif cmd_type == TcpCommand.CONNECT:
                _, ip, port, target_name = cmd
                current_ip = ip
                current_port = port
                self._target_name = target_name

                self.log_message.emit(
                    "[{}] [TCP Client] 正在连接 {} ({}:{})...".format(
                        timestamp(), target_name, ip, port
                    )
                )

                if self._do_connect(ip, port):
                    self.connection_changed.emit(True, target_name)
                    self.log_message.emit(
                        "[{}] [TCP Client] 连接 {} 成功!".format(
                            timestamp(), target_name
                        )
                    )
                else:
                    self.connection_changed.emit(False, target_name)

            elif cmd_type == TcpCommand.DISCONNECT:
                if self._socket:
                    try:
                        self._socket.shutdown(socket.SHUT_RDWR)
                    except Exception:
                        pass
                    self._socket.close()
                    self._socket = None
                self.connection_changed.emit(False, self._target_name)
                self.log_message.emit(
                    "[{}] [TCP Client] 已断开与 {} 的连接".format(
                        timestamp(), self._target_name
                    )
                )

            elif cmd_type == TcpCommand.SEND:
                _, z = cmd
                if self._socket is None:
                    self.data_sent_result.emit(False, "未建立连接, 请先连接目标服务端")
                    self.log_message.emit(
                        "[{}] [TCP Client] 发送失败: 未建立连接".format(timestamp())
                    )
                    continue

                try:
                    data_str = f"{z:.2f}"
                    self._socket.sendall(data_str.encode("utf-8"))
                    self.data_sent_result.emit(
                        True, f"Z={z:.2f} mm")
                    self.log_message.emit(
                        "[{}] [TCP Client] Z高度发送成功: Z={:.2f} mm".format(
                            timestamp(), z
                        )
                    )
                except (socket.error, OSError) as e:
                    self.data_sent_result.emit(False, "发送失败: {}".format(str(e)))
                    self.log_message.emit(
                        "[{}] [TCP Client] 发送错误: {}, 尝试重连...".format(
                            timestamp(), str(e)
                        )
                    )
                    if self._socket:
                        try:
                            self._socket.close()
                        except Exception:
                            pass
                        self._socket = None
                    self.connection_changed.emit(False, self._target_name)

                    if self._auto_reconnect and current_ip:
                        self.log_message.emit(
                            "[{}] [TCP Client] 正在重新连接 {}...".format(
                                timestamp(), self._target_name
                            )
                        )
                        time.sleep(self._reconnect_interval)
                        if self._do_connect(current_ip, current_port):
                            self.connection_changed.emit(True, self._target_name)
                            self.log_message.emit(
                                "[{}] [TCP Client] 重连 {} 成功!".format(
                                    timestamp(), self._target_name
                                )
                            )
                            try:
                                data_str = f"{z:.2f}\n"
                                self._socket.sendall(data_str.encode("utf-8"))
                            except Exception:
                                pass

        if self._socket:
            try:
                self._socket.close()
            except Exception:
                pass
            self._socket = None

# ============================================================================
# 可点击的图片标签
# ============================================================================
class ClickableLabel(QLabel):
    """支持鼠标点击事件的 QLabel, 返回图像坐标"""

    clicked = pyqtSignal(int, int)  # x, y (图像像素坐标)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self._frame_w: int = 1280
        self._frame_h: int = 720

    def set_frame_size(self, w: int, h: int):
        """由 MainWindow 在每次显示图像时调用, 记录原始帧尺寸."""
        self._frame_w = w
        self._frame_h = h

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            x, y = self._image_coord(event.localPos())
            if x >= 0 and y >= 0:
                self.clicked.emit(x, y)
        super().mousePressEvent(event)

    def _image_coord(self, pos) -> tuple[int, int]:
        """将控件坐标映射到原始帧像素坐标 (绕过 pixmap DPR 歧义)."""
        fw = self._frame_w    # 原始帧宽
        fh = self._frame_h    # 原始帧高
        lw = self.width()     # 控件逻辑宽度
        lh = self.height()    # 控件逻辑高度

        if fw <= 0 or fh <= 0 or lw <= 0 or lh <= 0:
            return -1, -1

        # 控件内等比例缩放后的显示区域尺寸
        scale = min(lw / fw, lh / fh)
        dw = fw * scale
        dh = fh * scale

        offset_x = (lw - dw) / 2.0
        offset_y = (lh - dh) / 2.0

        ix = int((pos.x() - offset_x) / scale)
        iy = int((pos.y() - offset_y) / scale)

        if 0 <= ix < fw and 0 <= iy < fh:
            return ix, iy
        return -1, -1

# ============================================================================
# 连接状态指示灯
# ============================================================================
class StatusIndicator(QLabel):
    """圆形状态指示灯"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(16, 16)
        self.set_status("idle")

    def set_status(self, status: str):
        size = 16
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        if status == "connected":
            painter.setBrush(QColor(0, 255, 80))
        elif status == "error":
            painter.setBrush(QColor(255, 60, 60))
        else:
            painter.setBrush(QColor(100, 100, 100))

        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, size, size)
        painter.end()

        self.setPixmap(pixmap)

# ============================================================================
# [v6.0] 机械臂 TCP 同步通信客户端 (Dobot 协议)
# ============================================================================
class DobotTcpClient:
    """轻量级机械臂TCP同步通信客户端, 封装Dobot协议的基本指令"""

    def __init__(self):
        self._socket: socket.socket | None = None
        self._lock = threading.Lock()
        self._recv_timeout = 10.0

    def connect(self, ip: str, port: int) -> bool:
        """建立TCP连接, 返回是否成功"""
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.settimeout(5)
            self._socket.connect((ip, port))
            self._socket.settimeout(self._recv_timeout)
            return True
        except Exception:
            self._socket = None
            return False

    def disconnect(self):
        """断开TCP连接"""
        if self._socket:
            try:
                self._socket.close()
            except Exception:
                pass
            self._socket = None

    def send_command(self, cmd: str) -> str:
        """
        发送命令字符串并接收回复.
        Dobot 协议: 命令以换行符结束, 回复格式因指令而异.
        """
        with self._lock:
            if self._socket is None:
                return ""
            try:
                self._socket.sendall((cmd + '\n').encode('utf-8'))
                data = self._socket.recv(4096)
                return data.decode('utf-8', errors='replace').strip()
            except (socket.timeout, socket.error, OSError):
                return ""

    def movj(self, x: float, y: float, z: float,
             rx: float, ry: float, rz: float, v: int = 30) -> bool:
        """
        关节运动 (Pose 模式) 到目标位姿.
        对应 Dobot 指令: MovJ(pose={x,y,z,rx,ry,rz},v=30)
        """
        cmd = (f"MovJ(pose={{{x:.4f},{y:.4f},{z:.4f},"
               f"{rx:.4f},{ry:.4f},{rz:.4f}}},v={v})")
        reply = self.send_command(cmd)
        return self._parse_error_id(reply) == 0

    def get_pose(self) -> tuple | None:
        """
        查询机械臂当前笛卡尔位姿.
        回复格式: ErrorID,{x,y,z,rx,ry,rz},GetPose();
        Returns: (x, y, z, rx, ry, rz) 或 None
        """
        reply = self.send_command("GetPose()")
        return self._parse_pose_reply(reply)

    def robot_mode(self) -> int:
        """
        查询机器人当前模式.
        回复格式: ErrorID,{mode},RobotMode();
        5 = 使能且空闲, 7 = 运行中, 9 = 报警
        Returns: 模式码, 失败返回 -1
        """
        reply = self.send_command("RobotMode()")
        return self._parse_robot_mode(reply)

    def wait_arrival(self, timeout: float = 30.0) -> bool:
        """
        轮询 RobotMode 直到机器人回到空闲模式 (mode=5).
        检测到空闲后额外等待0.8s让机械臂完全稳定.
        """
        start = time.time()
        while time.time() - start < timeout:
            mode = self.robot_mode()
            if mode == 5:                    # ROBOT_MODE_ENABLE / idle
                time.sleep(0.8)              # 额外稳定时间
                return True
            if mode in (9,):                 # ERROR
                return False
            time.sleep(0.5)
        return False

    # ------------------------------------------------------------------
    # 回复解析 (静态方法)
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_error_id(reply: str) -> int:
        """从 Dobot 回复中提取 ErrorID (开头的整数)"""
        import re
        match = re.search(r'^(-?\d+)', reply)
        return int(match.group(1)) if match else -999

    @staticmethod
    def _parse_pose_reply(reply: str) -> tuple | None:
        """从 GetPose() 回复中提取位姿 {x,y,z,rx,ry,rz}"""
        import re
        match = re.search(r'\{([^}]+)\}', reply)
        if not match:
            return None
        try:
            parts = [float(v.strip()) for v in match.group(1).split(',')]
            if len(parts) == 6:
                return tuple(parts)
        except ValueError:
            pass
        return None

    @staticmethod
    def _parse_robot_mode(reply: str) -> int:
        """从 RobotMode() 回复中提取模式码"""
        import re
        match = re.search(r'\{(\d+)\}', reply)
        return int(match.group(1)) if match else -1

# ============================================================================
# [v8.2] 机械臂回观测位姿后台线程
# ============================================================================
class MoveToPoseWorker(QThread):
    """后台执行「回到观测点」, 避免阻塞 UI (移动 + 等待到达耗时数秒)."""

    log_message = pyqtSignal(str)   # 跨线程安全日志 (转发到主线程 _append_log)
    finished_move = pyqtSignal(bool)  # 是否到达观测位姿

    def __init__(self, main_window: "MainWindow", parent=None):
        super().__init__(parent)
        self._main = main_window

    def run(self):
        # log 回调转发为 Qt 信号, 保证从后台线程写日志不会崩溃
        arrived = self._main._move_to_observe_pose(log=self.log_message.emit)
        self.finished_move.emit(arrived)


# ============================================================================
# 自定义深色风格常量
# ============================================================================
DARK_STYLE = """
QMainWindow {
    background-color: #1a1a2e;
    color: #e0e0e0;
}
QGroupBox {
    color: #80cbc4;
    border: 2px solid #2a2a4a;
    border-radius: 8px;
    margin-top: 14px;
    font-size: 14px;
    font-weight: bold;
    padding-top: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px 0 6px;
    color: #80cbc4;
}
QLabel {
    color: #e0e0e0;
}
QPushButton {
    background-color: #2a2a4a;
    color: #e0e0e0;
    border: 1px solid #3a3a6a;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #3a3a6a;
    border-color: #80cbc4;
}
QPushButton:pressed {
    background-color: #1a1a3a;
}
QPushButton:disabled {
    background-color: #1a1a2a;
    color: #555555;
}
QPushButton#btnConnect {
    background-color: #00695c;
    border-color: #00897b;
}
QPushButton#btnConnect:hover {
    background-color: #00897b;
}
QPushButton#btnDisconnect {
    background-color: #6a1b1b;
    border-color: #8b2a2a;
}
QPushButton#btnDisconnect:hover {
    background-color: #8b2a2a;
}
QPushButton#btnSend {
    background-color: #1565c0;
    border-color: #1e88e5;
}
QPushButton#btnSend:hover {
    background-color: #1e88e5;
}
QPushButton#btnCameraOpen {
    background-color: #1b5e20;
    border-color: #2e7d32;
    padding: 10px 20px;
    font-size: 14px;
}
QPushButton#btnCameraOpen:hover {
    background-color: #2e7d32;
    border-color: #4caf50;
}
QPushButton#btnCameraClose {
    background-color: #b71c1c;
    border-color: #c62828;
    padding: 10px 20px;
    font-size: 14px;
}
QPushButton#btnCameraClose:hover {
    background-color: #c62828;
    border-color: #ef5350;
}
QPushButton#btnQuickCalib {
    background-color: #4a148c;
    border-color: #6a1b9a;
    padding: 6px 12px;
    font-size: 12px;
}
QPushButton#btnQuickCalib:hover {
    background-color: #6a1b9a;
    border-color: #9c27b0;
}
QPushButton#btnReturnObserve {
    background-color: #1b5e20;
    border-color: #2e7d32;
    font-weight: bold;
}
QPushButton#btnReturnObserve:hover {
    background-color: #2e7d32;
    border-color: #4caf50;
}
QPushButton#btnReturnObserve:disabled {
    background-color: #1a1a2a;
    color: #555555;
}
QPushButton#btnReadObserve {
    background-color: #00695c;
    border-color: #00897b;
    font-weight: bold;
}
QPushButton#btnReadObserve:hover {
    background-color: #00897b;
    border-color: #26a69a;
}
QRadioButton {
    color: #e0e0e0;
    font-size: 13px;
    spacing: 6px;
}
QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 2px solid #3a3a6a;
    background-color: #1a1a2e;
}
QRadioButton::indicator:checked {
    background-color: #80cbc4;
    border-color: #80cbc4;
}
QLineEdit {
    background-color: #12122a;
    color: #ffffff;
    border: 1px solid #3a3a6a;
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 13px;
}
QLineEdit:focus {
    border-color: #80cbc4;
}
QTextEdit {
    background-color: #0d0d1a;
    color: #b0bec5;
    border: 1px solid #2a2a4a;
    border-radius: 6px;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
    padding: 6px;
}
QSplitter::handle {
    background-color: #2a2a4a;
    width: 2px;
}
/* [v5.0] QComboBox / QSpinBox 样式 */
QComboBox {
    background-color: #12122a;
    color: #ffffff;
    border: 1px solid #3a3a6a;
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 13px;
}
QComboBox:focus {
    border-color: #80cbc4;
}
QComboBox::drop-down {
    border: none;
    background-color: #2a2a4a;
    border-radius: 0 5px 5px 0;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #12122a;
    color: #e0e0e0;
    selection-background-color: #3a3a6a;
    border: 1px solid #2a2a4a;
}
QDoubleSpinBox:focus {
    border-color: #80cbc4;
}
QDoubleSpinBox {
    background-color: #12122a;
    color: #ffffff;
    border: 1px solid #3a3a6a;
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 13px;
}
/* [v8.0] 转换后高度 Z 高亮标签 */
QLabel#TargetCoordLabel {
    color: #ffab00;
    background-color: #0d0d22;
    border-radius: 5px;
    padding: 4px 12px;
}
QLabel#CalibStatusLabel {
    color: #80cbc4;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
    padding: 8px;
    background-color: #0a0a18;
    border: 1px solid #2a2a4a;
    border-radius: 4px;
}
"""

# ============================================================================
# [v8.1] Z轴多点经验映射快速标定对话框 (最小二乘法)
# ============================================================================
class ZMappingCalibrationDialog(QDialog):
    """Z轴多点经验映射快速标定 (最小二乘法).

    以 QTableWidget 管理多组标定点 (默认 5 组, 可动态增删),
    用 numpy.polyfit 最小二乘拟合 Target_Z = k * Vision_Z + b,
    输出 RMSE / R² / 最大残差点等精度指标, 结果可保存到 config.json。
    """

    MIN_POINTS = 3          # 有效数据点下限
    DEFAULT_ROWS = 5        # 默认预设行数
    MIN_DEPTH_SPAN = 15.0   # 视觉深度极差阈值 (mm), 防止所有点同高度导致奇异
    RMSE_WARN = 3.0         # RMSE 告警阈值 (mm)
    K_RANGE = (-100.0, 100.0)
    B_RANGE = (-2000.0, 2000.0)

    def __init__(self, main_window: "MainWindow"):
        super().__init__(main_window)
        self._main = main_window
        self.setWindowTitle("Z轴多点经验映射快速标定 (最小二乘法)")
        self.setMinimumSize(780, 620)
        self._fit_result = None  # 最近一次成功拟合结果 dict
        self._init_ui()
        self._load_last_points()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        hint = QLabel(
            "① 在相机画面上点击目标物块 → ② 点该行「读取深度」填入 Vision_Z → "
            "③ 点「读取机械臂Z」填入 Robot_Z。\n"
            "视觉深度取自所选点 9x9 邻域的中位数 (已抗噪)。双击表格数值可手动修改。\n"
            "拟合条件: 有效点 ≥ {} 组, 且视觉深度极差 > {:.0f} mm。".format(
                self.MIN_POINTS, self.MIN_DEPTH_SPAN))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #80cbc4; font-size: 12px;")
        root.addWidget(hint)

        # 核心表格
        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(
            ["序号", "视觉深度 Vision_Z (mm)", "机械臂真实高度 Robot_Z (mm)", "操作"])
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSelectionMode(QTableWidget.SingleSelection)
        self._table.setEditTriggers(QTableWidget.DoubleClicked | QTableWidget.EditKeyPressed)
        self._table.verticalHeader().setVisible(False)
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        self._table.setColumnWidth(0, 50)
        self._table.setColumnWidth(3, 220)
        self._table.setAlternatingRowColors(True)
        self._table.setStyleSheet(
            "QTableWidget { background-color: #0d0d1a; color: #e0e0e0; "
            "gridline-color: #2a2a4a; border: 1px solid #2a2a4a; "
            "alternate-background-color: #12122a; }"
            "QHeaderView::section { background-color: #2a2a4a; color: #80cbc4; "
            "border: none; padding: 6px; font-weight: bold; }"
            "QTableWidget::item:selected { background-color: #3a3a6a; }")
        root.addWidget(self._table, 1)

        # 结果与精度反馈区
        self._lbl_result = QLabel(
            "拟合公式: Target_Z = k * Vision_Z + b\n"
            "斜率 k = [未计算],  截距 b = [未计算]")
        self._lbl_result.setMinimumHeight(96)
        self._lbl_result.setWordWrap(True)
        self._lbl_result.setAlignment(Qt.AlignCenter)
        self._lbl_result.setFont(QFont("Consolas", 11, QFont.Bold))
        self._set_result_style("#80cbc4")
        root.addWidget(self._lbl_result)

        # 行操作按钮 (添加 / 删除)
        row_btn = QHBoxLayout()
        self._btn_add = QPushButton("添加数据点")
        self._btn_del = QPushButton("删除选中行")
        row_btn.addWidget(self._btn_add)
        row_btn.addWidget(self._btn_del)
        row_btn.addStretch()
        root.addLayout(row_btn)

        # 底部主按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self._btn_fit = QPushButton("执行最小二乘拟合")
        self._btn_fit.setObjectName("btnQuickCalib")
        self._btn_apply = QPushButton("应用并保存到配置")
        self._btn_apply.setObjectName("btnSend")
        self._btn_clear = QPushButton("清空数据")
        self._btn_close = QPushButton("关闭")
        for b in (self._btn_fit, self._btn_apply, self._btn_clear, self._btn_close):
            b.setMinimumHeight(40)
            b.setFont(QFont("Microsoft YaHei", 11, QFont.Bold))
        self._btn_fit.setMinimumWidth(150)
        self._btn_apply.setMinimumWidth(170)
        self._btn_clear.setMinimumWidth(100)
        self._btn_close.setMinimumWidth(90)
        btn_row.addWidget(self._btn_fit)
        btn_row.addWidget(self._btn_apply)
        btn_row.addWidget(self._btn_clear)
        btn_row.addWidget(self._btn_close)
        btn_row.addStretch()
        root.addLayout(btn_row)

        # 信号
        self._btn_add.clicked.connect(self._add_row)
        self._btn_del.clicked.connect(self._del_selected_row)
        self._btn_clear.clicked.connect(self._clear_rows)
        self._btn_fit.clicked.connect(self._on_fit)
        self._btn_apply.clicked.connect(self._on_apply)
        self._btn_close.clicked.connect(self.reject)

    def _set_result_style(self, color: str):
        self._lbl_result.setStyleSheet(
            "color: {}; font-family: Consolas; font-size: 12px; padding: 8px; "
            "background-color: #0a0a18; border: 1px solid #2a2a4a; "
            "border-radius: 4px;".format(color))

    # ------------------------------------------------------------------
    # 表格行管理
    # ------------------------------------------------------------------
    def _add_row(self, vision=None, robot=None):
        row = self._table.rowCount()
        self._table.insertRow(row)

        num_item = QTableWidgetItem(str(row + 1))
        num_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        num_item.setTextAlignment(Qt.AlignCenter)
        self._table.setItem(row, 0, num_item)

        vit = QTableWidgetItem("" if vision is None else "{:.2f}".format(vision))
        vit.setTextAlignment(Qt.AlignCenter)
        self._table.setItem(row, 1, vit)

        rit = QTableWidgetItem("" if robot is None else "{:.2f}".format(robot))
        rit.setTextAlignment(Qt.AlignCenter)
        self._table.setItem(row, 2, rit)

        btn_v = QPushButton("读取深度")
        btn_v.setToolTip("填入主界面当前点击点 9x9 邻域中位数深度")
        btn_r = QPushButton("读取机械臂Z")
        btn_r.setToolTip("通过 TCP GetPose() 读取机械臂当前真实 Z")
        btn_v.setFixedWidth(78)
        btn_r.setFixedWidth(104)
        btn_v.clicked.connect(lambda _=False, item=vit: self._read_depth(item))
        btn_r.clicked.connect(lambda _=False, item=rit: self._read_robot_z(item))

        wrap = QWidget()
        hb = QHBoxLayout(wrap)
        hb.setContentsMargins(4, 2, 4, 2)
        hb.setSpacing(6)
        hb.addWidget(btn_v)
        hb.addWidget(btn_r)
        self._table.setCellWidget(row, 3, wrap)

    def _del_selected_row(self):
        rows = sorted({i.row() for i in self._table.selectedIndexes()}, reverse=True)
        if not rows:
            QMessageBox.information(self, "提示", "请先选中要删除的行。")
            return
        for r in rows:
            self._table.removeRow(r)
        self._renumber()

    def _clear_rows(self):
        self._table.setRowCount(0)
        for _ in range(self.DEFAULT_ROWS):
            self._add_row()
        self._fit_result = None
        self._lbl_result.setText(
            "拟合公式: Target_Z = k * Vision_Z + b\n"
            "斜率 k = [未计算],  截距 b = [未计算]")
        self._set_result_style("#80cbc4")

    def _renumber(self):
        for r in range(self._table.rowCount()):
            self._table.item(r, 0).setText(str(r + 1))

    # ------------------------------------------------------------------
    # 数据读取 (视觉深度 / 机械臂 Z)
    # ------------------------------------------------------------------
    def _read_depth(self, vit: QTableWidgetItem):
        """把主界面最近一次点击的 (9x9 ROI 中位数) 视觉深度填入单元格."""
        try:
            if not self._main._last_click_valid:
                QMessageBox.warning(self, "无有效深度",
                    "尚未在画面上选取目标点。\n请先在相机画面点击目标物块。")
                return
            z = float(self._main._current_z)
            if not (0.0 < z <= 2000.0):
                QMessageBox.warning(self, "深度超限",
                    "当前视觉深度 {:.2f} mm 超出范围 (0, 2000] mm。".format(z))
                return
            vit.setText("{:.2f}".format(z))
            self._main._append_log(
                "[{}] [五点标定] 读取视觉深度 (9x9 ROI中位数): {:.2f} mm".format(
                    timestamp(), z))
        except Exception as e:
            QMessageBox.warning(self, "读取失败", "读取视觉深度失败:\n{}".format(str(e)))

    def _read_robot_z(self, rit: QTableWidgetItem):
        """通过 TCP GetPose() 读取机械臂当前真实 Z 坐标 (mm) 填入单元格."""
        tcp = DobotTcpClient()
        tcp._recv_timeout = 3.0
        try:
            self._main._append_log(
                "[{}] [五点标定] 正在读取机械臂 Z ({}:{})...".format(
                    timestamp(), DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT))
            if not tcp.connect(DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT):
                QMessageBox.warning(self, "连接失败",
                    "无法连接到机械臂 {}:{}。\n请检查机械臂是否开机并使能。".format(
                        DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT))
                return
            pose = tcp.get_pose()
            if pose is None:
                QMessageBox.warning(self, "读取失败",
                    "无法从机械臂获取当前位姿 (GetPose 返回无效)。\n请确认机械臂已使能。")
                return
            z = float(pose[2])
            rit.setText("{:.2f}".format(z))
            self._main._append_log(
                "[{}] [五点标定] 读取机械臂 Z: {:.2f} mm".format(timestamp(), z))
        except Exception as e:
            QMessageBox.warning(self, "通信异常", "读取机械臂 Z 失败:\n{}".format(str(e)))
        finally:
            tcp.disconnect()

    # ------------------------------------------------------------------
    # 数据提取与最小二乘拟合
    # ------------------------------------------------------------------
    def _get_points(self):
        """收集所有有效标定点, 返回 [(vision, robot), ...].

        有效点: 视觉深度与机械臂高度均可解析为浮点, 且视觉深度 > 0。
        """
        points = []
        for r in range(self._table.rowCount()):
            vit = self._table.item(r, 1)
            rit = self._table.item(r, 2)
            vtxt = vit.text().strip() if vit else ""
            rtxt = rit.text().strip() if rit else ""
            try:
                v = float(vtxt)
                z = float(rtxt)
            except ValueError:
                continue
            if v > 0.0:
                points.append((v, z))
        return points

    @staticmethod
    def _r2(y: np.ndarray, pred: np.ndarray) -> float:
        ss_res = float(np.sum((y - pred) ** 2))
        ss_tot = float(np.sum((y - np.mean(y)) ** 2))
        if ss_tot == 0.0:
            return 1.0
        return 1.0 - ss_res / ss_tot

    def _fit(self):
        """最小二乘拟合, 返回结果 dict (含 ok 标志)."""
        points = self._get_points()
        n = len(points)
        if n < self.MIN_POINTS:
            return {"ok": False, "reason": "not_enough", "n": n}

        try:
            zv = np.array([p[0] for p in points], dtype=float)
            zr = np.array([p[1] for p in points], dtype=float)
        except Exception:
            return {"ok": False, "reason": "error", "msg": "数据解析失败"}

        span = float(np.ptp(zv))
        if span < self.MIN_DEPTH_SPAN:
            return {"ok": False, "reason": "span_small", "n": n, "span": span}

        try:
            k, b = np.polyfit(zv, zr, 1)
            k, b = float(k), float(b)
            pred = k * zv + b
            resid = zr - pred
            rmse = float(np.sqrt(np.mean(resid ** 2)))
            r2 = self._r2(zr, pred)
            i_max = int(np.argmax(np.abs(resid)))
            return {
                "ok": True, "k": k, "b": b, "n": n, "rmse": rmse, "r2": r2,
                "max_err": float(resid[i_max]),
                "max_point": (float(zv[i_max]), float(zr[i_max])),
                "points": points,
            }
        except Exception as e:
            return {"ok": False, "reason": "error", "msg": str(e)}

    def _show_fit_error(self, r: dict):
        if r["reason"] == "not_enough":
            msg = "有效数据点不足 (当前 {} 组, 至少需要 {} 组)".format(r["n"], self.MIN_POINTS)
        elif r["reason"] == "span_small":
            msg = "视觉深度极差过小 (当前 {:.1f} mm, 需 > {:.0f} mm)".format(
                r["span"], self.MIN_DEPTH_SPAN)
        else:
            msg = "拟合异常: {}".format(r.get("msg", "未知错误"))
        self._lbl_result.setText("拟合失败\n" + msg)
        self._set_result_style("#ff5252")

    # ------------------------------------------------------------------
    # 槽函数: 拟合 / 应用
    # ------------------------------------------------------------------
    @pyqtSlot()
    def _on_fit(self):
        """执行最小二乘拟合并刷新精度反馈 (不保存)."""
        r = self._fit()
        if not r["ok"]:
            self._fit_result = None
            self._show_fit_error(r)
            return
        self._fit_result = r
        lines = [
            "拟合公式: Target_Z = k * Vision_Z + b",
            "斜率 k = {:.4f},  截距 b = {:.2f} mm".format(r["k"], r["b"]),
            "RMSE = ±{:.2f} mm,  R² = {:.4f},  拟合点数 = {}".format(
                r["rmse"], r["r2"], r["n"]),
            "最大残差: {:.2f} mm @ Vision_Z={:.1f}, Robot_Z={:.1f}".format(
                r["max_err"], r["max_point"][0], r["max_point"][1]),
        ]
        if r["rmse"] > self.RMSE_WARN:
            lines.append("⚠ 数据离散度较高 (RMSE > {:.0f} mm)，建议检查偏差较大的点".format(
                self.RMSE_WARN))
            self._set_result_style("#ffab00")
        else:
            self._set_result_style("#00e676")
        self._lbl_result.setText("\n".join(lines))

    @pyqtSlot()
    def _on_apply(self):
        """重新拟合并应用: 同步 k/b 到主界面, 保存标定点与参数到 config.json."""
        r = self._fit()
        if not r["ok"]:
            self._show_fit_error(r)
            if r["reason"] == "not_enough":
                QMessageBox.warning(self, "标定失败",
                    "有效数据点不足 (至少 {} 组)".format(self.MIN_POINTS))
            elif r["reason"] == "span_small":
                QMessageBox.warning(self, "标定失败",
                    "视觉深度极差过小 (需 > {:.0f} mm)".format(self.MIN_DEPTH_SPAN))
            else:
                QMessageBox.warning(self, "标定失败",
                    "拟合异常: {}".format(r.get("msg", "未知错误")))
            return

        k, b = r["k"], r["b"]
        if not (self.K_RANGE[0] <= k <= self.K_RANGE[1]) or \
           not (self.B_RANGE[0] <= b <= self.B_RANGE[1]):
            QMessageBox.warning(self, "参数超限",
                "计算结果超出允许范围:\n"
                "  k = {:.4f} (允许 ±100)\n"
                "  b = {:.2f} mm (允许 ±2000)\n\n"
                "请检查标定点数据是否正确。".format(k, b))
            return

        main = self._main
        try:
            # 1. 同步主界面全局变量与输入框
            main._z_map_k = k
            main._z_map_b = b
            main._spin_zmap_k.blockSignals(True)
            main._spin_zmap_k.setValue(k)
            main._spin_zmap_k.blockSignals(False)
            main._spin_zmap_b.blockSignals(True)
            main._spin_zmap_b.setValue(b)
            main._spin_zmap_b.blockSignals(False)

            # 2. 保存标定点历史 + k/b 到 config.json
            main._calibration_points = [list(p) for p in r["points"]]
            main._save_config()

            # 3. 系统日志
            main._append_log(
                "[{}] [Z轴标定完成] {}点最小二乘拟合成功: k={:.4f}, b={:.2f}, RMSE=±{:.2f}mm".format(
                    timestamp(), r["n"], k, b, r["rmse"]))

            # 4. 提示并关闭
            QMessageBox.information(self, "标定完成",
                "最小二乘拟合完成并已保存！\n\n"
                "k = {:.4f}\n"
                "b = {:.2f} mm\n"
                "RMSE = ±{:.2f} mm\n"
                "R² = {:.4f}".format(k, b, r["rmse"], r["r2"]))
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "保存失败", "应用标定结果失败:\n{}".format(str(e)))

    def _load_last_points(self):
        """从主界面 (config.json 已加载) 恢复上次保存的标定点."""
        pts = getattr(self._main, "_calibration_points", None) or []
        self._table.setRowCount(0)
        for v, z in pts:
            self._add_row(v, z)
        while self._table.rowCount() < self.DEFAULT_ROWS:
            self._add_row()

# ============================================================================
# 主窗口
# ============================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Z轴高度测量与通信客户端 - Z-Only精简版")
        self.resize(1600, 950)

        # [v5.1] ROI 覆盖层状态 (持续显示 ~1s)
        self._overlay_rect: tuple | None = None     # (x1, y1, x2, y2)
        self._overlay_center: tuple | None = None    # (px, py)
        self._overlay_until: float = 0.0             # 覆盖层失效时间戳

        # ---- 状态变量 ----
        self._connected = False
        self._camera_running = False
        self._current_z: float = 0.0
        self._current_target_z: float = 0.0  # 最终下发 Target_Z
        self._frame_w: int = 1280    # [v5.1] 当前帧原始宽度 (用于坐标映射)
        self._frame_h: int = 720     # [v5.1] 当前帧原始高度
        self._depth_data: np.ndarray | None = None
        self._depth_intrinsics: rs.intrinsics | None = None
        self._last_click_valid = False

        # [v6.3] 观测位姿与 TCP 吸盘长度 (从 config.json 读取, 可 UI 修改)
        self._observe_pose: list = list(DEFAULT_OBSERVE_POSE)
        self._tcp_length_mm: float = DEFAULT_TCP_LENGTH_MM
        # [v7.1] Z 轴经验映射参数 (从 config.json 读取, 可 UI 修改)
        self._z_map_k: float = Z_MAP_K_DEFAULT
        self._z_map_b: float = Z_MAP_B_DEFAULT
        self._config_path = os.path.join(os.path.dirname(
            os.path.abspath(__file__)), "config.json")
        self._load_config()

        # ---- 工作线程 ----
        self._camera_worker: CameraWorker | None = None
        self._tcp_worker: TcpClientWorker | None = None
        self._move_worker: MoveToPoseWorker | None = None

        # ---- 初始化 UI ----
        self._init_ui()
        self._apply_style()
        self._connect_signals()

        # ---- 启动线程 ----
        self._start_threads()

    # ------------------------------------------------------------------
    # UI 初始化
    # ------------------------------------------------------------------
    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(10, 6, 10, 6)
        root_layout.setSpacing(6)

        # 1. 顶部状态栏
        header_layout = self._build_header()
        root_layout.addLayout(header_layout)

        # 2. 中部主体: 左侧画面 + 右侧面板
        body_splitter = QSplitter(Qt.Horizontal)
        body_splitter.setHandleWidth(2)

        left_panel = self._build_camera_panel()
        body_splitter.addWidget(left_panel)

        right_panel = self._build_tab1_coordinate()
        body_splitter.addWidget(right_panel)

        body_splitter.setStretchFactor(0, 7)
        body_splitter.setStretchFactor(1, 3)
        body_splitter.setSizes([1050, 500])
        root_layout.addWidget(body_splitter, 1)

        # 3. 底部日志
        log_panel = self._build_log_panel()
        root_layout.addWidget(log_panel)

        root_layout.setStretch(0, 0)
        root_layout.setStretch(1, 1)
        root_layout.setStretch(2, 0)

    def _build_header(self):
        layout = QHBoxLayout()

        title = QLabel("Z轴高度测量与通信客户端 [Z-Only精简版]")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        title.setStyleSheet("color: #80cbc4; padding: 4px 0px;")
        layout.addWidget(title)

        layout.addStretch()

        self._lbl_camera_status = QLabel("相机: 已关闭")
        self._lbl_camera_status.setFont(QFont("Microsoft YaHei", 10))
        self._lbl_camera_status.setStyleSheet("color: #888888;")
        layout.addWidget(self._lbl_camera_status)

        layout.addSpacing(10)

        layout.addSpacing(20)

        self._tcp_indicator = StatusIndicator()
        layout.addWidget(self._tcp_indicator)

        self._lbl_tcp_status = QLabel("TCP: 待机")
        self._lbl_tcp_status.setFont(QFont("Microsoft YaHei", 11))
        self._lbl_tcp_status.setStyleSheet("color: #888888;")
        layout.addWidget(self._lbl_tcp_status)

        layout.addSpacing(10)

        return layout

    def _build_camera_panel(self):
        panel = QGroupBox("相机画面 (左: RGB | 右: 深度)")
        layout = QVBoxLayout(panel)

        # --- [v9.0] 双画面并排: RGB (可点击取点) + 深度伪彩色 ---
        views_layout = QHBoxLayout()

        rgb_layout = QVBoxLayout()
        rgb_title = QLabel("RGB 画面")
        rgb_title.setAlignment(Qt.AlignCenter)
        rgb_title.setStyleSheet("color: #80cbc4; font-weight: bold;")
        rgb_layout.addWidget(rgb_title)

        self._camera_view = ClickableLabel()
        self._camera_view.setAlignment(Qt.AlignCenter)
        self._camera_view.setMinimumSize(480, 360)
        self._camera_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._camera_view.setStyleSheet(
            "background-color: #0a0a18; border: 2px solid #2a2a4a; border-radius: 6px;"
            "color: #555555;"
        )
        self._camera_view.setText("相机未开启\n点击下方\"打开相机\"按钮启动")
        self._camera_view.setFont(QFont("Microsoft YaHei", 14))
        rgb_layout.addWidget(self._camera_view, 1)

        depth_layout = QVBoxLayout()
        depth_title = QLabel("深度伪彩色图")
        depth_title.setAlignment(Qt.AlignCenter)
        depth_title.setStyleSheet("color: #80cbc4; font-weight: bold;")
        depth_layout.addWidget(depth_title)

        self._depth_view = QLabel()
        self._depth_view.setAlignment(Qt.AlignCenter)
        self._depth_view.setMinimumSize(480, 360)
        self._depth_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._depth_view.setStyleSheet(
            "background-color: #0a0a18; border: 2px solid #2a2a4a; border-radius: 6px;"
            "color: #555555;"
        )
        self._depth_view.setText("等待深度数据...")
        self._depth_view.setFont(QFont("Microsoft YaHei", 14))
        depth_layout.addWidget(self._depth_view, 1)

        views_layout.addLayout(rgb_layout, 1)
        views_layout.addLayout(depth_layout, 1)
        layout.addLayout(views_layout, 1)

        cam_ctrl_layout = QHBoxLayout()
        cam_ctrl_layout.addStretch()
        self._btn_camera_toggle = QPushButton("打开相机")
        self._btn_camera_toggle.setObjectName("btnCameraOpen")
        self._btn_camera_toggle.setFixedWidth(200)
        self._btn_camera_toggle.setMinimumHeight(38)
        self._btn_camera_toggle.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        cam_ctrl_layout.addWidget(self._btn_camera_toggle)
        cam_ctrl_layout.addStretch()
        layout.addLayout(cam_ctrl_layout)

        return panel

    # ==================================================================
    # ------------------------------------------------------------------
    # Tab 1: Z高度提取与通信
    # ------------------------------------------------------------------
    def _build_tab1_coordinate(self):
        """构建 Tab 1: Z高度提取 + 基座Z转换 + 机械臂位姿输入"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # ===== 坐标显示区 (Z-Only精简) =====
        coord_group = QGroupBox("Z轴高度提取结果")
        coord_layout = QGridLayout(coord_group)

        # 相机坐标系 Z
        coord_layout.addWidget(QLabel("相机坐标系"), 0, 0, 1, 2, Qt.AlignCenter)
        coord_layout.itemAtPosition(0, 0).widget().setStyleSheet(
            "color: #80cbc4; font-weight: bold;")

        coord_layout.addWidget(QLabel("Z_cam (高度):"), 1, 0, Qt.AlignRight)
        self._lbl_coord_z = self._make_coord_label("#00e5ff")
        coord_layout.addWidget(self._lbl_coord_z, 1, 1)

        # 分隔线
        sep = QLabel("── 转换后高度 Z ──")
        sep.setStyleSheet("color: #ffab00; font-weight: bold; padding: 4px 0px;")
        sep.setAlignment(Qt.AlignCenter)
        coord_layout.addWidget(sep, 2, 0, 1, 2)

        # 转换后高度 Z (线性映射结果)
        coord_layout.addWidget(QLabel("Z_target (转换):"), 3, 0, Qt.AlignRight)
        self._lbl_target_z = self._make_coord_label("#ffab00", "TargetCoordLabel")
        coord_layout.addWidget(self._lbl_target_z, 3, 1)

        # 状态
        self._lbl_coord_status = QLabel("请在画面上点击目标点")
        self._lbl_coord_status.setFont(QFont("Microsoft YaHei", 10))
        self._lbl_coord_status.setStyleSheet("color: #777777;")
        coord_layout.addWidget(self._lbl_coord_status, 4, 0, 1, 2, Qt.AlignCenter)

        layout.addWidget(coord_group)

        # ===== [v7.1] Z 轴映射参数 (紧凑单行, 与 config.json 绑定) =====
        zmap_row = QHBoxLayout()
        zmap_row.addWidget(QLabel("Z轴映射 k:"))
        self._spin_zmap_k = QDoubleSpinBox()
        self._spin_zmap_k.setRange(-100.0, 100.0)
        self._spin_zmap_k.setDecimals(3)
        self._spin_zmap_k.setSingleStep(0.001)
        self._spin_zmap_k.setValue(self._z_map_k)
        self._spin_zmap_k.setFixedWidth(110)
        self._spin_zmap_k.setToolTip(
            "经验映射斜率 k (默认 -1.164, 范围 ±100.00)")
        zmap_row.addWidget(self._spin_zmap_k)

        zmap_row.addWidget(QLabel("Z轴映射 b:"))
        self._spin_zmap_b = QDoubleSpinBox()
        self._spin_zmap_b.setRange(-2000.0, 2000.0)
        self._spin_zmap_b.setDecimals(2)
        self._spin_zmap_b.setSingleStep(0.1)
        self._spin_zmap_b.setSuffix(" mm")
        self._spin_zmap_b.setValue(self._z_map_b)
        self._spin_zmap_b.setFixedWidth(110)
        self._spin_zmap_b.setToolTip(
            "经验映射截距 b (默认 470.71, 范围 ±2000.00 mm)")
        zmap_row.addWidget(self._spin_zmap_b)

        # [v8.1] Z轴多点标定入口
        self._btn_quick_calib = QPushButton("Z轴多点标定")
        self._btn_quick_calib.setObjectName("btnQuickCalib")
        self._btn_quick_calib.setMinimumHeight(28)
        self._btn_quick_calib.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        self._btn_quick_calib.setToolTip(
            "表格化管理多组标定点, 用最小二乘拟合 k/b, 显示 RMSE/R² 精度")
        zmap_row.addWidget(self._btn_quick_calib)

        zmap_row.addStretch()
        layout.addLayout(zmap_row)

        # ===== [v6.3] 观测位姿 & TCP 设置 (保存即生效, 无需改源码重启) =====
        observe_group = QGroupBox("观测位姿 & TCP 设置 (保存即生效)")
        observe_layout = QGridLayout(observe_group)

        observe_labels_xyz = ["X (mm):", "Y (mm):", "Z (mm):"]
        observe_labels_rpy = ["Rx (deg):", "Ry (deg):", "Rz (deg):"]
        self._observe_pose_spinboxes: list[QDoubleSpinBox] = []

        for col, lbl in enumerate(observe_labels_xyz):
            observe_layout.addWidget(QLabel(lbl), 0, col * 2, Qt.AlignRight)
            spin = QDoubleSpinBox()
            spin.setRange(-9999.0, 9999.0)
            spin.setDecimals(2)
            spin.setSuffix(" mm")
            spin.setValue(self._observe_pose[col])
            spin.setFixedWidth(120)
            spin.setToolTip("观测位姿 {}".format(lbl.replace(':', '').strip()))
            observe_layout.addWidget(spin, 0, col * 2 + 1)
            self._observe_pose_spinboxes.append(spin)

        for col, lbl in enumerate(observe_labels_rpy):
            observe_layout.addWidget(QLabel(lbl), 1, col * 2, Qt.AlignRight)
            spin = QDoubleSpinBox()
            spin.setRange(-180.0, 180.0)
            spin.setDecimals(3)
            spin.setSuffix("°")
            spin.setValue(self._observe_pose[3 + col])
            spin.setFixedWidth(120)
            spin.setToolTip("观测位姿 {}".format(lbl.replace(':', '').strip()))
            observe_layout.addWidget(spin, 1, col * 2 + 1)
            self._observe_pose_spinboxes.append(spin)

        observe_layout.addWidget(QLabel("TCP吸盘长度 (mm):"), 2, 0, Qt.AlignRight)
        self._spin_tcp_length = QDoubleSpinBox()
        self._spin_tcp_length.setRange(-500.0, 500.0)
        self._spin_tcp_length.setDecimals(2)
        self._spin_tcp_length.setSuffix(" mm")
        self._spin_tcp_length.setValue(self._tcp_length_mm)
        self._spin_tcp_length.setFixedWidth(120)
        self._spin_tcp_length.setToolTip(
            "吸盘沿法兰 Z 轴负方向伸出的长度。已在机械臂端 SetTool 时填 0。")
        observe_layout.addWidget(self._spin_tcp_length, 2, 1)

        self._btn_read_observe = QPushButton("读取当前机械臂位姿 → 设为观测点")
        self._btn_read_observe.setObjectName("btnReadObserve")
        self._btn_read_observe.setMinimumHeight(34)
        self._btn_read_observe.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        self._btn_read_observe.setToolTip(
            "通过 GetPose() 读取机械臂当前笛卡尔坐标, 自动填入上方并保存为观测位姿")
        observe_layout.addWidget(self._btn_read_observe, 3, 0, 1, 6)

        self._btn_save_observe = QPushButton("保存手动设置")
        self._btn_save_observe.setMinimumHeight(28)
        self._btn_save_observe.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        self._btn_save_observe.setToolTip(
            "把上方手动修改的观测位姿与 TCP 长度写入 config.json 并立即生效")
        observe_layout.addWidget(self._btn_save_observe, 4, 0, 1, 6)

        layout.addWidget(observe_group)

        # ===== 网络通信控制区 (原有) =====
        net_group = QGroupBox("网络通信与目标切换")
        net_layout = QVBoxLayout(net_group)

        radio_layout = QHBoxLayout()
        self._radio_2d_vision = QRadioButton("发送至 2D 视觉服务端")
        self._radio_robot = QRadioButton("发送至 机械臂服务端")
        self._radio_2d_vision.setChecked(True)

        self._radio_group = QButtonGroup()
        self._radio_group.addButton(self._radio_2d_vision, 0)
        self._radio_group.addButton(self._radio_robot, 1)

        radio_layout.addWidget(self._radio_2d_vision)
        radio_layout.addWidget(self._radio_robot)
        net_layout.addLayout(radio_layout)

        ip_layout = QHBoxLayout()
        ip_layout.addWidget(QLabel("目标 IP:"))
        self._edit_ip = QLineEdit(DEFAULT_2D_VISION_IP)
        self._edit_ip.setPlaceholderText("输入目标 IP 地址")
        ip_layout.addWidget(self._edit_ip, 1)

        ip_layout.addWidget(QLabel("端口:"))
        self._edit_port = QLineEdit(str(DEFAULT_2D_VISION_PORT))
        self._edit_port.setPlaceholderText("端口")
        self._edit_port.setFixedWidth(80)
        ip_layout.addWidget(self._edit_port)
        net_layout.addLayout(ip_layout)

        conn_btn_layout = QHBoxLayout()
        self._btn_connect = QPushButton("连接")
        self._btn_connect.setObjectName("btnConnect")

        self._btn_disconnect = QPushButton("断开")
        self._btn_disconnect.setObjectName("btnDisconnect")
        self._btn_disconnect.setEnabled(False)

        conn_btn_layout.addWidget(self._btn_connect)
        conn_btn_layout.addWidget(self._btn_disconnect)
        net_layout.addLayout(conn_btn_layout)

        # [v6.0] Z-Only发送模式
        self._btn_send = QPushButton("发送高度Z")
        self._btn_send.setObjectName("btnSend")
        self._btn_send.setMinimumHeight(40)
        self._btn_send.setEnabled(False)
        self._btn_send.setFont(QFont("Microsoft YaHei", 13, QFont.Bold))
        net_layout.addWidget(self._btn_send)

        self._lbl_send_mode = QLabel("发送模式: 高度Z (映射后)")
        self._lbl_send_mode.setFont(QFont("Microsoft YaHei", 9))
        self._lbl_send_mode.setStyleSheet("color: #689f63;")
        net_layout.addWidget(self._lbl_send_mode, alignment=Qt.AlignCenter)

        layout.addWidget(net_group)

        # ===== 快捷操作区 (原有) =====
        quick_group = QGroupBox("快捷操作")
        quick_layout = QVBoxLayout(quick_group)

        self._btn_return_observe = QPushButton("回到观测点")
        self._btn_return_observe.setObjectName("btnReturnObserve")
        self._btn_return_observe.setMinimumHeight(36)
        self._btn_return_observe.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        self._btn_return_observe.setToolTip(
            "一键把机械臂开回观测位姿 (俯视桌面), 测量完物块后快速复位")
        quick_layout.addWidget(self._btn_return_observe)

        self._btn_clear_coord = QPushButton("清除Z高度")
        self._btn_clear_log = QPushButton("清空日志")
        quick_layout.addWidget(self._btn_clear_coord)
        quick_layout.addWidget(self._btn_clear_log)

        layout.addWidget(quick_group)

        layout.addStretch()

        return panel

    def _build_log_panel(self):
        panel = QGroupBox("系统实时日志")
        panel.setMaximumHeight(200)
        layout = QVBoxLayout(panel)

        self._log_view = QTextEdit()
        self._log_view.setReadOnly(True)
        self._log_view.setMaximumHeight(140)
        self._log_view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        layout.addWidget(self._log_view)

        return panel

    def _make_coord_label(self, color: str = "#00e5ff",
                          object_name: str = "") -> QLabel:
        """创建坐标显示标签"""
        label = QLabel("---.-- mm")
        label.setFont(QFont("Consolas", 20, QFont.Bold))
        label.setStyleSheet(
            f"color: {color}; background-color: #0d0d22; "
            f"border-radius: 5px; padding: 4px 12px;"
        )
        if object_name:
            label.setObjectName(object_name)
        label.setMinimumWidth(180)
        label.setAlignment(Qt.AlignCenter)
        return label

    def _apply_style(self):
        self.setStyleSheet(DARK_STYLE)

    # ------------------------------------------------------------------
    # 信号连接
    # ------------------------------------------------------------------
    def _connect_signals(self):
        # 相机点击
        self._camera_view.clicked.connect(self._on_image_clicked)

        # 相机开关
        self._btn_camera_toggle.clicked.connect(self._on_toggle_camera)

        # Radio 目标切换
        self._radio_group.buttonClicked[int].connect(self._on_target_changed)

        # 连接 / 断开 / 发送
        self._btn_connect.clicked.connect(self._on_connect)
        self._btn_disconnect.clicked.connect(self._on_disconnect)
        self._btn_send.clicked.connect(self._on_send_coordinate)

        # 快捷操作
        self._btn_return_observe.clicked.connect(self._on_return_to_observe)
        self._btn_clear_coord.clicked.connect(self._clear_coordinates)
        self._btn_clear_log.clicked.connect(self._log_view.clear)

        self._btn_read_observe.clicked.connect(self._on_read_observe_pose)
        self._btn_save_observe.clicked.connect(self._on_save_observe_pose)

        # [v7.1] Z 轴映射参数 (改动即时持久化)
        self._spin_zmap_k.valueChanged.connect(self._on_zmap_param_changed)
        self._spin_zmap_b.valueChanged.connect(self._on_zmap_param_changed)

        # [v8.1] Z轴多点标定
        self._btn_quick_calib.clicked.connect(self._on_open_quick_calib)

    def _start_threads(self):
        self._tcp_worker = TcpClientWorker()
        self._tcp_worker.connection_changed.connect(self._on_connection_changed)
        self._tcp_worker.log_message.connect(self._append_log)
        self._tcp_worker.data_sent_result.connect(self._on_send_result)
        self._tcp_worker.start()

    # ------------------------------------------------------------------
    # 槽函数: 相机
    # ------------------------------------------------------------------
    @pyqtSlot(np.ndarray)
    def _on_frame_rgb(self, frame: np.ndarray):
        if self._camera_worker is None:
            return
        # [v5.1] 持续绘制 ROI 覆盖层 (绿色方框 + 红色十字)
        if self._overlay_until > time.time():
            frame = frame.copy()
            if self._overlay_rect is not None:
                cv2.rectangle(frame, self._overlay_rect[0], self._overlay_rect[1],
                              (0, 255, 80), 2)
            if self._overlay_center is not None:
                cv2.drawMarker(frame, self._overlay_center, (0, 0, 255),
                               cv2.MARKER_CROSS, 20, 2)
        h, w = frame.shape[:2]
        self._frame_h, self._frame_w = h, w  # 记录原始尺寸供坐标映射
        self._camera_view.set_frame_size(w, h)
        self._display_image(frame, self._camera_view)

    @pyqtSlot(np.ndarray)
    def _on_frame_depth(self, frame: np.ndarray):
        if self._camera_worker is not None:
            self._display_image(frame, self._depth_view)

    @pyqtSlot(np.ndarray)
    def _on_depth_data(self, depth: np.ndarray):
        self._depth_data = depth

    @pyqtSlot(object)
    def _on_intrinsics(self, intrinsics):
        self._depth_intrinsics = intrinsics

    @pyqtSlot(bool)
    def _on_camera_status(self, ok: bool):
        if ok:
            self._camera_running = True
            self._lbl_camera_status.setText("相机: 运行中")
            self._lbl_camera_status.setStyleSheet("color: #00e676;")
            self._btn_camera_toggle.setText("关闭相机")
            self._btn_camera_toggle.setObjectName("btnCameraClose")
            self._btn_camera_toggle.style().unpolish(self._btn_camera_toggle)
            self._btn_camera_toggle.style().polish(self._btn_camera_toggle)
        else:
            self._camera_running = False
            self._lbl_camera_status.setText("相机: 未就绪")
            self._lbl_camera_status.setStyleSheet("color: #ff5252;")
            self._btn_camera_toggle.setText("打开相机")
            self._btn_camera_toggle.setObjectName("btnCameraOpen")
            self._btn_camera_toggle.style().unpolish(self._btn_camera_toggle)
            self._btn_camera_toggle.style().polish(self._btn_camera_toggle)

    @pyqtSlot()
    def _on_toggle_camera(self):
        if self._camera_running:
            self._append_log("[{}] [Camera] 正在关闭相机...".format(timestamp()))
            if self._camera_worker is not None:
                self._camera_worker.stop()
                self._camera_worker = None
            self._camera_running = False
            self._depth_data = None
            self._depth_intrinsics = None
            self._clear_coordinates()
            self._lbl_camera_status.setText("相机: 已关闭")
            self._lbl_camera_status.setStyleSheet("color: #888888;")
            self._btn_camera_toggle.setText("打开相机")
            self._btn_camera_toggle.setObjectName("btnCameraOpen")
            self._btn_camera_toggle.style().unpolish(self._btn_camera_toggle)
            self._btn_camera_toggle.style().polish(self._btn_camera_toggle)
            self._camera_view.clear()
            self._camera_view.setText("相机已关闭\n点击\"打开相机\"开始")
            self._camera_view.setFont(QFont("Microsoft YaHei", 14))
            self._camera_view.setStyleSheet(
                "background-color: #0a0a18; border: 2px solid #2a2a4a; border-radius: 6px;"
                "color: #555555;"
            )
            self._depth_view.clear()
            self._depth_view.setText("等待深度数据...")
            self._depth_view.setFont(QFont("Microsoft YaHei", 14))
            self._append_log("[{}] [Camera] 相机已关闭".format(timestamp()))
        else:
            self._append_log("[{}] [Camera] 正在启动相机...".format(timestamp()))
            self._lbl_camera_status.setText("相机: 启动中...")
            self._lbl_camera_status.setStyleSheet("color: #ffab00;")
            self._btn_camera_toggle.setEnabled(False)
            self._btn_camera_toggle.setText("启动中...")

            self._camera_worker = CameraWorker()
            self._camera_worker.frame_rgb_ready.connect(self._on_frame_rgb)
            self._camera_worker.frame_depth_ready.connect(self._on_frame_depth)
            self._camera_worker.depth_data_ready.connect(self._on_depth_data)
            self._camera_worker.depth_intrinsics_ready.connect(self._on_intrinsics)
            self._camera_worker.camera_status.connect(self._on_camera_status)
            self._camera_worker.log_message.connect(self._append_log)
            self._camera_worker.start()

            self._btn_camera_toggle.setEnabled(True)

    def _display_image(self, frame: np.ndarray, view: QLabel = None):
        """把 BGR 帧等比缩放后显示到指定视图 (默认 RGB 视图)."""
        view = view or self._camera_view
        h, w, ch = frame.shape
        bytes_per_line = ch * w
        qimg = QImage(frame.data, w, h, bytes_per_line, QImage.Format_BGR888)
        pixmap = QPixmap.fromImage(qimg)
        # 匹配显示器设备像素比, 保证高 DPI 下坐标映射准确
        pixmap.setDevicePixelRatio(view.devicePixelRatioF())
        scaled = pixmap.scaled(
            view.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        view.setPixmap(scaled)

    # ------------------------------------------------------------------
    # [v5.0] 槽函数: 图像点击 → Z高度提取 + 基座Z转换
    # ------------------------------------------------------------------
    @pyqtSlot(int, int)
    def _on_image_clicked(self, px: int, py: int):
        """用户在图像上点击, 使用 ROI 中位数滤波提取稳定 3D 坐标并转换到基坐标系"""
        if self._depth_data is None or self._depth_intrinsics is None:
            self._lbl_coord_status.setText("深度数据未就绪, 请等待相机初始化")
            self._lbl_coord_status.setStyleSheet("color: #ff5252;")
            self._append_log("[{}] [Vision] 坐标提取失败: 深度数据未就绪".format(timestamp()))
            return

        h, w = self._depth_data.shape
        if px < 0 or px >= w or py < 0 or py >= h:
            return

        # --- [v5.1] ROI 中位数滤波: 以点击点为中心取 9x9 区域 ---
        half = ROI_HALF
        y1, y2 = max(0, py - half), min(h, py + half + 1)
        x1, x2 = max(0, px - half), min(w, px + half + 1)
        roi = self._depth_data[y1:y2, x1:x2]

        # 剔除无效值 (0, NaN, Inf)
        valid = roi[(roi > 0) & np.isfinite(roi)]

        if len(valid) == 0:
            self._lbl_coord_status.setText("当前区域深度无效，请检查距离是否小于30cm或反光")
            self._lbl_coord_status.setStyleSheet("color: #ff5252;")
            self._append_log("[{}] [Vision] 坐标提取失败: ROI 内无有效深度 ({}x{} 区域)".format(
                timestamp(), x2 - x1, y2 - y1))
            return

        # 中位数作为最终深度值 (米)
        depth_m = float(np.median(valid))

        # 深度异常拦截: >1500mm 或 <100mm 视为异常 (防止反光、过近、或测距失败)
        if depth_m > 1.5 or depth_m < 0.1:
            depth_mm = depth_m * 1000.0
            self._lbl_coord_status.setText("深度值异常(反光或过近)，请重新选取目标")
            self._lbl_coord_status.setStyleSheet("color: #ff5252;")
            self._append_log("[{}] [Vision] 深度值异常(反光或过近): {:.1f} mm ({:.4f} m). 阈值: [100, 1500] mm. 放弃本次点击.".format(
                timestamp(), depth_mm, depth_m))
            return

        # --- [v5.1] 设置持久覆盖层: 绿色 ROI 矩形框 + 红色中心十字 (持续 ~1.2s) ---
        self._overlay_rect = ((x1, y1), (x2 - 1, y2 - 1))
        self._overlay_center = (px, py)
        self._overlay_until = time.time() + 1.2

        # Step 1: 使用中位深度 + 点击像素反投影到相机坐标系
        intr = self._depth_intrinsics
        point_3d = rs.rs2_deproject_pixel_to_point(intr, [px, py], depth_m)

        z_mm = point_3d[2] * 1000.0

        self._current_z = z_mm
        self._last_click_valid = True

        # 更新相机Z高度显示
        self._lbl_coord_z.setText("{:.2f} mm".format(z_mm))

        self._append_log("[{}] [Vision] Z轴高度={:.2f}mm (ROI中位数深度={:.4f}m, 有效点数={})".format(
            timestamp(), z_mm, depth_m, len(valid)))

        # Step 2: 计算映射后高度 Z — 线性映射 Target_Z = k * Vision_Z + b
        vision_z = z_mm  # 相机原始深度 (Vision_Z)
        self._current_target_z = self._z_map_k * vision_z + self._z_map_b
        self._lbl_target_z.setText("{:.1f} mm".format(self._current_target_z))

        self._lbl_coord_status.setText("高度Z已计算")
        self._lbl_coord_status.setStyleSheet("color: #00e676;")
        self._lbl_send_mode.setText("发送模式: 高度Z (映射后)")
        self._lbl_send_mode.setStyleSheet("color: #ffab00;")

        self._append_log(
            "[{}] [坐标提取] 映射后高度Z={:.1f} mm".format(
                timestamp(), self._current_target_z))

        if self._connected:
            self._btn_send.setEnabled(True)

        # 点击即把映射后的高度 Z 自动发送给当前目标 (默认 2D 视觉), 不再下发抓取指令
        self._send_z_height()

    # ------------------------------------------------------------------
    # [v6.3] 配置持久化 (观测位姿 / TCP 吸盘长度 / Z 映射参数)
    # ------------------------------------------------------------------
    def _load_config(self):
        """从 config.json 加载所有可调配置, 文件不存在/损坏则用默认值."""
        self._observe_pose = list(DEFAULT_OBSERVE_POSE)
        self._tcp_length_mm = DEFAULT_TCP_LENGTH_MM
        # [v7.1] Z 轴经验映射参数默认值
        self._z_map_k = Z_MAP_K_DEFAULT
        self._z_map_b = Z_MAP_B_DEFAULT
        # [v8.1] 标定点历史数据 (多点标定)
        self._calibration_points: list = []
        try:
            if not os.path.exists(self._config_path):
                return
            with open(self._config_path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)

            # 观测位姿 (6 个数: x,y,z,rx,ry,rz)
            pose = cfg.get('observe_pose', None)
            if isinstance(pose, (list, tuple)) and len(pose) == 6:
                vals = [float(v) for v in pose]
                if (all(-9999.0 <= v <= 9999.0 for v in vals[:3]) and
                        all(-180.0 <= v <= 180.0 for v in vals[3:])):
                    self._observe_pose = vals

            # TCP 吸盘长度
            tcp = float(cfg.get('tcp_length_mm', DEFAULT_TCP_LENGTH_MM))
            if -500.0 <= tcp <= 500.0:
                self._tcp_length_mm = tcp

            # [v7.1] 经验映射 k / b
            k = float(cfg.get('z_map_k', Z_MAP_K_DEFAULT))
            b = float(cfg.get('z_map_b', Z_MAP_B_DEFAULT))
            if -100.0 <= k <= 100.0:
                self._z_map_k = k
            if -2000.0 <= b <= 2000.0:
                self._z_map_b = b

            # [v8.1] 标定点历史数据
            pts = cfg.get('calibration_points', [])
            if isinstance(pts, list):
                cleaned = []
                for p in pts:
                    if isinstance(p, (list, tuple)) and len(p) == 2:
                        try:
                            v, z = float(p[0]), float(p[1])
                            if v > 0.0:
                                cleaned.append([v, z])
                        except (TypeError, ValueError):
                            continue
                self._calibration_points = cleaned
        except Exception:
            pass

    def _save_config(self):
        """将当前所有可调配置写入 config.json (保留已有字段)."""
        try:
            cfg = {}
            if os.path.exists(self._config_path):
                try:
                    with open(self._config_path, 'r', encoding='utf-8') as f:
                        cfg = json.load(f)
                except Exception:
                    cfg = {}
            cfg['observe_pose'] = list(self._observe_pose)
            cfg['tcp_length_mm'] = self._tcp_length_mm
            cfg['z_map_k'] = self._z_map_k
            cfg['z_map_b'] = self._z_map_b
            cfg['calibration_points'] = list(self._calibration_points)
            with open(self._config_path, 'w', encoding='utf-8') as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self._append_log("[{}] [System] 保存配置失败: {}".format(
                timestamp(), str(e)))

    def _move_to_observe_pose(self, log=None) -> bool:
        """把机械臂开到观测位姿 (俯视桌面). 阻塞执行 (TCP 超时 2s).

        log: 可选日志回调. 后台线程调用时传入 Qt 信号发射函数 (跨线程安全),
             主线程调用时缺省用 self._append_log。
        """
        log = log or self._append_log
        log("[{}] [Robot] 正在移动到观测位姿 {} ...".format(
            timestamp(), self._observe_pose))
        tcp = DobotTcpClient()
        try:
            tcp._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            tcp._socket.settimeout(2.0)
            tcp._socket.connect((DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT))
            x, y, z, rx, ry, rz = self._observe_pose
            if not tcp.movj(x, y, z, rx, ry, rz, v=30):
                log("[{}] [Robot] ⚠ 观测位姿 MovJ 发送失败, 请检查机械臂是否使能".format(
                    timestamp()))
                return False
            arrived = tcp.wait_arrival(timeout=30)
            if arrived:
                log("[{}] [Robot] ✅ 已到达观测位姿".format(timestamp()))
            else:
                log("[{}] [Robot] ⚠ 等待到达超时, 请确认已到达观测位姿再测量".format(
                    timestamp()))
            return arrived
        except Exception as e:
            log("[{}] [Robot] ⚠ 移动到观测位姿异常: {}".format(
                timestamp(), str(e)))
            return False
        finally:
            tcp.disconnect()

    @pyqtSlot()
    def _on_return_to_observe(self):
        """一键回到观测点: 后台线程执行, 不阻塞 UI."""
        if self._move_worker is not None and self._move_worker.isRunning():
            self._append_log("[{}] [Robot] 正在移动中, 请稍候...".format(timestamp()))
            return
        self._append_log("[{}] [Robot] 已发送「回到观测点」指令...".format(timestamp()))
        self._btn_return_observe.setEnabled(False)
        self._move_worker = MoveToPoseWorker(self)
        self._move_worker.log_message.connect(self._append_log)
        self._move_worker.finished_move.connect(self._on_move_finished)
        self._move_worker.start()

    @pyqtSlot(bool)
    def _on_move_finished(self, arrived: bool):
        """移动线程结束: 恢复按钮可用."""
        self._btn_return_observe.setEnabled(True)

    @pyqtSlot(int)
    def _on_target_changed(self, idx: int):
        if idx == 0:
            self._edit_ip.setText(DEFAULT_2D_VISION_IP)
            self._edit_port.setText(str(DEFAULT_2D_VISION_PORT))
            self._append_log("[{}] [UI] 切换目标: 2D 视觉服务端".format(timestamp()))
        elif idx == 1:
            self._edit_ip.setText(DEFAULT_ROBOT_IP)
            self._edit_port.setText(str(DEFAULT_ROBOT_PORT))
            self._append_log("[{}] [UI] 切换目标: 机械臂服务端".format(timestamp()))

    # ------------------------------------------------------------------
    # 槽函数: TCP 连接 / 断开
    # ------------------------------------------------------------------
    @pyqtSlot()
    def _on_connect(self):
        ip = self._edit_ip.text().strip()
        port_text = self._edit_port.text().strip()

        if not ip:
            self._append_log("[{}] [Error] IP 地址不能为空".format(timestamp()))
            return

        try:
            port = int(port_text)
            if not (1 <= port <= 65535):
                raise ValueError("端口范围 1-65535")
        except ValueError:
            self._append_log("[{}] [Error] 无效的端口号".format(timestamp()))
            return

        if self._radio_2d_vision.isChecked():
            target_name = "2D 视觉服务端"
        else:
            target_name = "机械臂服务端"

        self._btn_connect.setEnabled(False)
        self._tcp_worker.connect_to(ip, port, target_name)

    @pyqtSlot()
    def _on_disconnect(self):
        self._tcp_worker.disconnect()

    @pyqtSlot(bool, str)
    def _on_connection_changed(self, connected: bool, target_name: str):
        self._connected = connected

        if connected:
            self._tcp_indicator.set_status("connected")
            self._lbl_tcp_status.setText("TCP: 已连接 ({})".format(target_name))
            self._lbl_tcp_status.setStyleSheet("color: #00e676;")
            self._btn_connect.setEnabled(False)
            self._btn_disconnect.setEnabled(True)
            if self._last_click_valid:
                self._btn_send.setEnabled(True)
        else:
            self._tcp_indicator.set_status("idle")
            self._lbl_tcp_status.setText("TCP: 待机")
            self._lbl_tcp_status.setStyleSheet("color: #888888;")
            self._btn_connect.setEnabled(True)
            self._btn_disconnect.setEnabled(False)
            self._btn_send.setEnabled(False)

    # ------------------------------------------------------------------
    # [v8.0] 发送高度 Z: 只把映射后的高度 Z 通过 TCP 发给当前目标 (默认 2D 视觉),
    # 不再下发机械臂抓取指令。
    # ------------------------------------------------------------------
    def _send_z_height(self) -> bool:
        """把映射后的高度 Z 发送给当前选中的目标 (2D 视觉 / 机械臂服务端)."""
        if not self._last_click_valid:
            self._append_log("[{}] [Error] 无有效高度Z可发送".format(timestamp()))
            return False

        z = self._current_target_z

        if not self._connected:
            self._lbl_coord_status.setText("未连接目标, 高度Z未发送")
            self._lbl_coord_status.setStyleSheet("color: #ff5252;")
            self._append_log(
                "[{}] [TCP Client] 未连接目标服务端, 高度Z未发送".format(timestamp()))
            return False

        self._tcp_worker.send_coordinate(z)
        self._append_log(
            "[{}] [TCP Client] 提交高度Z发送: {:.2f} mm".format(timestamp(), z))
        return True

    @pyqtSlot()
    def _on_send_coordinate(self):
        """发送按钮: 手动重新发送当前高度Z."""
        self._send_z_height()

    @pyqtSlot(bool, str)
    def _on_send_result(self, success: bool, msg: str):
        if success:
            self._lbl_coord_status.setText("数据发送成功: {}".format(msg))
            self._lbl_coord_status.setStyleSheet("color: #00e676;")
        else:
            self._lbl_coord_status.setText("发送失败: {}".format(msg))
            self._lbl_coord_status.setStyleSheet("color: #ff5252;")

    # ------------------------------------------------------------------
    # 槽函数: 日志 & 辅助
    # ------------------------------------------------------------------
    @pyqtSlot(str)
    def _append_log(self, msg: str):
        self._log_view.append(msg)
        scrollbar = self._log_view.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    # ------------------------------------------------------------------
    # [v7.1] 槽函数: Z 轴映射参数
    # ------------------------------------------------------------------
    @pyqtSlot()
    def _on_zmap_param_changed(self):
        """k/b 数值变化时立即更新变量并持久化到 config.json."""
        self._z_map_k = self._spin_zmap_k.value()
        self._z_map_b = self._spin_zmap_b.value()
        self._save_config()

    @pyqtSlot()
    def _on_open_quick_calib(self):
        """打开「Z轴多点标定」非模态对话框 (可同时点击图像采样)."""
        dlg = getattr(self, "_quick_calib_dialog", None)
        if dlg is not None:
            dlg.raise_()
            dlg.activateWindow()
            return

        dlg = ZMappingCalibrationDialog(self)
        dlg.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
        dlg.finished.connect(self._on_quick_calib_closed)
        self._quick_calib_dialog = dlg
        dlg.show()

    @pyqtSlot()
    def _on_quick_calib_closed(self):
        """标定对话框关闭后清理引用."""
        self._quick_calib_dialog = None

    @pyqtSlot()
    def _on_read_observe_pose(self):
        """通过 TCP GetPose() 读取机械臂当前笛卡尔位姿, 填入输入框并保存为观测点."""
        tcp = DobotTcpClient()
        tcp._recv_timeout = 3.0
        try:
            self._append_log("[{}] [Robot] 正在读取机械臂当前位姿 ({}:{})...".format(
                timestamp(), DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT))
            if not tcp.connect(DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT):
                QMessageBox.warning(
                    self, "连接失败",
                    "无法连接到机械臂 {}:{}。\n请检查机械臂是否开机并使能。".format(
                        DEFAULT_ROBOT_IP, DEFAULT_ROBOT_CONTROL_PORT))
                return
            pose = tcp.get_pose()
            if pose is None:
                QMessageBox.warning(
                    self, "读取失败",
                    "无法从机械臂获取当前位姿 (GetPose 返回无效)。\n请确认机械臂已使能。")
                return
            # 填入 6 个输入框并同步保存
            for spin, val in zip(self._observe_pose_spinboxes, pose):
                spin.setValue(float(val))
            self._observe_pose = [float(v) for v in pose]
            self._save_config()
            self._append_log(
                "[{}] [Robot] ✅ 已读取当前位姿并保存为观测点: {}".format(
                    timestamp(), self._observe_pose))
            QMessageBox.information(
                self, "已保存",
                "已读取机械臂当前位姿并保存为观测点:\n"
                "X={:.2f}  Y={:.2f}  Z={:.2f}\n"
                "Rx={:.2f}  Ry={:.2f}  Rz={:.2f}".format(*self._observe_pose))
        except Exception as e:
            QMessageBox.warning(self, "通信异常",
                "读取机械臂当前位姿失败:\n{}".format(str(e)))
        finally:
            tcp.disconnect()

    @pyqtSlot()
    def _on_save_observe_pose(self):
        """读取观测位姿与 TCP 输入框, 更新变量并保存到 config.json (立即生效)."""
        try:
            values = [s.value() for s in self._observe_pose_spinboxes]
            if len(values) != 6:
                return
            self._observe_pose = values
            self._tcp_length_mm = self._spin_tcp_length.value()
        except Exception as e:
            self._append_log("[{}] [System] 读取观测位姿设置失败: {}".format(
                timestamp(), str(e)))
            return

        self._save_config()
        self._append_log(
            "[{}] [System] 观测位姿已更新并保存: {} (TCP: {:.1f} mm)".format(
                timestamp(), self._observe_pose, self._tcp_length_mm))

        # 询问是否立即移动到新观测位姿 (避免重启)
        reply = QMessageBox.question(
            self, "设置已保存",
            "观测位姿与 TCP 设置已保存并立即生效。\n\n"
            "是否立即将机械臂移动到新的观测位姿?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if reply == QMessageBox.Yes:
            self._on_return_to_observe()

    def _clear_coordinates(self):
        self._current_z = 0.0
        self._current_target_z = 0.0
        self._last_click_valid = False
        self._lbl_coord_z.setText("---.-- mm")
        self._lbl_target_z.setText("---.-- mm")
        self._lbl_coord_status.setText("请点击图像选择目标点")
        self._lbl_coord_status.setStyleSheet("color: #777777;")
        self._btn_send.setEnabled(False)
        self._append_log("[{}] [UI] Z高度已清除".format(timestamp()))

    # ------------------------------------------------------------------
    # 窗口关闭
    # ------------------------------------------------------------------
    def closeEvent(self, event):
        if self._tcp_worker is not None:
            self._tcp_worker.stop()
        if self._camera_worker is not None:
            self._camera_worker.stop()
        if self._move_worker is not None and self._move_worker.isRunning():
            self._move_worker.wait(3000)
        self._append_log("[{}] [System] 程序已关闭".format(timestamp()))
        event.accept()

# ============================================================================
# 程序入口
# ============================================================================
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ZHeightClient_v6")

    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    window = MainWindow()
    window.show()

    window._append_log("[{}] [System] Z轴高度测量客户端 v6.0 (Z-Only精简版) 启动".format(timestamp()))
    window._append_log("[{}] [System] 请点击\"打开相机\"按钮启动相机".format(timestamp()))
    if REALSENSE_AVAILABLE:
        window._append_log("[{}] [System] RealSense SDK 已加载".format(timestamp()))
    else:
        window._append_log("[{}] [System] 警告: pyrealsense2 未安装, 相机功能不可用".format(timestamp()))
    window._append_log("[{}] [System] OpenCV {}".format(timestamp(), cv2.__version__))
    window._append_log("[{}] [System] Z轴映射: k={}, b={:.2f} (配置来源: {})".format(
        timestamp(), window._z_map_k, window._z_map_b, window._config_path))
    window._append_log("[{}] [System] 观测位姿: {} (TCP吸盘长度: {:.1f} mm)".format(
        timestamp(), window._observe_pose, window._tcp_length_mm))

    # [v6.2] 启动后自动开到写死的观测位姿 (任务书要求)
    QTimer.singleShot(800, window._move_to_observe_pose)

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

