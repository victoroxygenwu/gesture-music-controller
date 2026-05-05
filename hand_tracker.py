"""
手部检测模块
使用 MediaPipe 进行手部检测和关键点提取
支持 MediaPipe 0.10.x 新版 API
"""
import cv2
import numpy as np
from collections import deque
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import mediapipe as mp
from config import config


class HandTracker:
    """手部追踪器类"""
    
    # MediaPipe 关键点索引（与旧API兼容）
    WRIST = 0              # 手腕
    THUMB_CMC = 1          # 拇指根
    THUMB_MCP = 2          # 拇指第二关节
    THUMB_IP = 3           # 拇指第一关节
    THUMB_TIP = 4          # 拇指尖
    
    INDEX_MCP = 5          # 食指根
    INDEX_PIP = 6          # 食指第二关节
    INDEX_DIP = 7          # 食指第一关节
    INDEX_TIP = 8          # 食指尖
    
    MIDDLE_MCP = 9         # 中指根
    MIDDLE_PIP = 10        # 中指第二关节
    MIDDLE_DIP = 11        # 中指第一关节
    MIDDLE_TIP = 12        # 中指尖
    
    RING_MCP = 13          # 无名指根
    RING_PIP = 14          # 无名指第二关节
    RING_DIP = 15          # 无名指第一关节
    RING_TIP =16          # 无名指尖
    
    PINKY_MCP = 17         # 小指根
    PINKY_PIP = 18         # 小指第二关节
    PINKY_DIP = 19         # 小指第一关节
    PINKY_TIP = 20         # 小指尖
    
    # 关键点列表
    FINGER_TIPS = [THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
    FINGER_MCPS = [WRIST, INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP]
    
    def __init__(self):
        """初始化 MediaPipe 手部检测模块"""
        # 配置选项
        base_options = python.BaseOptions(model_asset_path='mediapipe/models/hand_landmarker.task')
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,  # 视频流模式
            num_hands=config.max_hands,            # 最大手数
            min_hand_detection_confidence=config.min_detection_confidence,
            min_hand_presence_confidence=config.min_tracking_confidence,
            min_tracking_confidence=config.min_tracking_confidence
        )
        
        # 创建手部检测器
        self.detector = vision.HandLandmarker.create_from_options(options)
        
        # 滑动平均窗口 - 用于平滑关键点
        self.landmark_history = {}
        
        # 上一帧时间戳
        self.prev_timestamp = None
    
    def process_frame(self, frame):
        """
        处理一帧图像，检测手部
        
        Args:
            frame: BGR格式的图像
            
        Returns:
            results: MediaPipe检测结果
        """
        # 将 OpenCV BGR 图像转换为 MediaPipe Image
        # MediaPipe 需要 RGB 格式
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 创建 MediaPipe Image (MediaPipe 0.10.x 使用 mp.Image)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        
        # 检测手部
        results = self.detector.detect_for_video(mp_image, int(cv2.getTickCount()))
        
        return results
    
    def get_landmarks(self, results, frame_shape):
        """
        从检测结果中提取关键点坐标
        
        Args:
            results: MediaPipe检测结果 (HandLandmarkerResult)
            frame_shape: 帧的形状 (height, width)
            
        Returns:
            hands_data: 每只手的字典列表，包含关键点和手部信息
        """
        hands_data = []
        h, w = frame_shape[:2]
        
        if results and results.hand_landmarks:
            for idx, hand_landmarks in enumerate(results.hand_landmarks):
                hand_dict = {
                    'landmarks': [],        # 归一化的关键点
                    'landmarks_pixel': [],  # 像素坐标的关键点
                    'landmarks_smoothed': [],  # 平滑后的关键点
                    'hand_type': None,      # 'Left' 或 'Right'
                    'bbox': None            # 手部边界框
                }
                
                # 获取手的类型
                if results.handedness and idx < len(results.handedness):
                    hand_dict['hand_type'] = results.handedness[idx][0].category_name
                
                # 提取关键点
                landmarks = []
                landmarks_pixel = []
                
                for landmark in hand_landmarks:
                    # 归一化坐标 (0-1)
                    landmarks.append([landmark.x, landmark.y, landmark.z])
                    # 像素坐标
                    landmarks_pixel.append([landmark.x * w, landmark.y * h, landmark.z * w])
                
                hand_dict['landmarks'] = np.array(landmarks)
                hand_dict['landmarks_pixel'] = np.array(landmarks_pixel)
                
                # 计算边界框
                x_coords = [lm[0] for lm in landmarks_pixel]
                y_coords = [lm[1] for lm in landmarks_pixel]
                hand_dict['bbox'] = {
                    'x_min': min(x_coords),
                    'x_max': max(x_coords),
                    'y_min': min(y_coords),
                    'y_max': max(y_coords)
                }
                
                # 应用平滑滤波
                hand_dict['landmarks_smoothed'] = self._smooth_landmarks(
                    hand_dict['landmarks_pixel'], idx
                )
                
                hands_data.append(hand_dict)
        
        return hands_data
    
    def _smooth_landmarks(self, landmarks, hand_idx):
        """
        对关键点应用滑动平均滤波
        
        Args:
            landmarks: 当前的像素坐标关键点
            hand_idx: 手部索引
            
        Returns:
            smoothed: 平滑后的关键点
        """
        if hand_idx not in self.landmark_history:
            self.landmark_history[hand_idx] = deque(maxlen=config.smoothing_window)
        
        self.landmark_history[hand_idx].append(landmarks)
        
        # 计算滑动平均
        history_array = np.array(self.landmark_history[hand_idx])
        smoothed = np.mean(history_array, axis=0)
        
        return smoothed
    
    def draw_landmarks(self, frame, hands_data, active_gesture=None):
        """
        在图像上绘制手部骨架和关键点
        
        Args:
            frame: 输入图像
            hands_data: 手部数据列表
            active_gesture: 当前激活的手势名称
            
        Returns:
            frame: 绘制后的图像
        """
        if not hands_data:
            return frame
        
        for hand_dict in hands_data:
            landmarks = hand_dict['landmarks_smoothed']
            
            if config.show_skeleton:
                self._draw_connections(frame, landmarks)
            
            if config.show_landmarks:
                self._draw_points(frame, landmarks)
            
            # 不再在画面中心绘制食指指尖圆圈，避免遮挡UI
        
        return frame
    
    def _draw_connections(self, frame, landmarks):
        """绘制手部骨架连接"""
        # 手掌连接
        palm_connections = [
            (self.WRIST, self.INDEX_MCP),
            (self.WRIST, self.MIDDLE_MCP),
            (self.WRIST, self.RING_MCP),
            (self.WRIST, self.PINKY_MCP),
        ]
        
        # 手指连接
        finger_connections = [
            # 拇指
            (self.THUMB_TIP, self.THUMB_IP),
            (self.THUMB_IP, self.THUMB_MCP),
            (self.THUMB_MCP, self.WRIST),
            # 食指
            (self.INDEX_TIP, self.INDEX_DIP),
            (self.INDEX_DIP, self.INDEX_PIP),
            (self.INDEX_PIP, self.INDEX_MCP),
            # 中指
            (self.MIDDLE_TIP, self.MIDDLE_DIP),
            (self.MIDDLE_DIP, self.MIDDLE_PIP),
            (self.MIDDLE_PIP, self.MIDDLE_MCP),
            # 无名指
            (self.RING_TIP, self.RING_DIP),
            (self.RING_DIP, self.RING_PIP),
            (self.RING_PIP, self.RING_MCP),
            # 小指
            (self.PINKY_TIP, self.PINKY_DIP),
            (self.PINKY_DIP, self.PINKY_PIP),
            (self.PINKY_PIP, self.PINKY_MCP),
        ]
        
        all_connections = palm_connections + finger_connections
        
        for start_idx, end_idx in all_connections:
            start_point = (int(landmarks[start_idx][0]), int(landmarks[start_idx][1]))
            end_point = (int(landmarks[end_idx][0]), int(landmarks[end_idx][1]))
            cv2.line(frame, start_point, end_point, config.skeleton_color, 2)
    
    def _draw_points(self, frame, landmarks):
        """绘制关键点"""
        for i, landmark in enumerate(landmarks):
            x, y = int(landmark[0]), int(landmark[1])
            
            # 指尖用特殊颜色标记
            if i in self.FINGER_TIPS:
                color = (255, 0, 0)  # 蓝色
                radius = 6
            else:
                color = (0, 255, 0)  # 绿色
                radius = 4
            
            cv2.circle(frame, (x, y), radius, color, -1)
    
    def reset(self):
        """重置追踪器状态"""
        self.landmark_history = {}


def get_finger_distance(landmarks, tip_idx, mcp_idx):
    """
    计算手指长度（指尖到掌心的距离）
    
    Args:
        landmarks: 关键点数组
        tip_idx: 指尖索引
        mcp_idx: MCP关节索引
        
    Returns:
        distance: 归一化的距离
    """
    tip = landmarks[tip_idx]
    mcp = landmarks[mcp_idx]
    
    distance = np.sqrt(
        (tip[0] - mcp[0])**2 + 
        (tip[1] - mcp[1])**2
    )
    
    return distance


def get_point_distance(p1, p2):
    """
    计算两点之间的欧几里得距离
    
    Args:
        p1, p2: 关键点坐标 [x, y, z]
        
    Returns:
        distance: 归一化的距离
    """
    distance = np.sqrt(
        (p1[0] - p2[0])**2 + 
        (p1[1] - p2[1])**2 +
        (p1[2] - p2[2])**2
    )
    return distance
