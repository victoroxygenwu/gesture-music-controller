"""
手势识别模块
手势设计：
1. 张开手掌（4+指伸展） = 暂停/播放
2. 单指方向（食指向左/右/上/下） = 控制音乐

"""

import numpy as np
from collections import deque
from hand_tracker import HandTracker
from config import config


class GestureRecognizer:
    """手势识别器 v5.4"""

    # 手势类型
    GESTURE_NONE = "none"
    GESTURE_PALM = "palm"                     # 张开手掌 - 暂停/播放
    GESTURE_POINT_RIGHT = "point_right"        # 食指向右 - 下一首
    GESTURE_POINT_LEFT = "point_left"         # 食指向左 - 上一首
    GESTURE_POINT_UP = "point_up"             # 食指向上 - 音量+
    GESTURE_POINT_DOWN = "point_down"         # 食指向下 - 音量-

    def __init__(self):
        """初始化手势识别器"""
        self.tracker = HandTracker()

        # 手势历史 - 用于稳定识别
        self.gesture_history = deque(maxlen=8)
        self.current_gesture = self.GESTURE_NONE

        # 手势冷却时间
        self.gesture_cooldown = 0

        # 上一帧的手指状态（用于调试）
        self.last_fingers_state = None

    def process(self, frame):
        """处理一帧图像，识别手势"""
        # 检测手部
        results = self.tracker.process_frame(frame)

        # 提取关键点
        hands_data = self.tracker.get_landmarks(results, frame.shape)

        # 绘制手部骨架
        frame = self.tracker.draw_landmarks(frame, hands_data, self.current_gesture)

        # 识别手势
        gesture = self._recognize_gesture(hands_data)

        # 更新手势历史，使用投票机制
        if gesture != self.GESTURE_NONE:
            self.gesture_history.append(gesture)
            # 至少有一半以上的帧识别为同一手势才确认
            if len(self.gesture_history) >= 5:
                gesture_counts = {}
                for g in self.gesture_history:
                    gesture_counts[g] = gesture_counts.get(g, 0) + 1
                confirmed_gesture = max(gesture_counts, key=gesture_counts.get)
                if gesture_counts[confirmed_gesture] >= 4:
                    if self.current_gesture != confirmed_gesture:
                        self.current_gesture = confirmed_gesture
        else:
            self.gesture_history.clear()
            self.current_gesture = self.GESTURE_NONE

        # 更新冷却时间
        if self.gesture_cooldown > 0:
            self.gesture_cooldown -= 1

        return frame, self.current_gesture, hands_data

    def _recognize_gesture(self, hands_data):
        """识别手势（整合版）"""
        if not hands_data:
            return self.GESTURE_NONE

        hand = hands_data[0]
        landmarks = hand['landmarks_smoothed']

        # 获取手指状态
        fingers = self._fingers_up(landmarks)
        self.last_fingers_state = fingers

        # 1. 检测张开手掌（4+指伸展）
        if self._is_palm_extended(fingers):
            return self.GESTURE_PALM

        # 2. 检测单指方向
        direction = self._get_index_direction(landmarks, fingers)
        if direction:
            return direction

        return self.GESTURE_NONE

    def _fingers_up(self, landmarks):
        """
        检测每根手指是否伸直
        使用 Y 坐标比较法：指尖 Y < PIP Y = 手指伸展
        """
        fingers = []

        # 拇指：比较指尖和IP的X坐标（拇指水平运动）
        thumb_tip = landmarks[HandTracker.THUMB_TIP]
        thumb_ip = landmarks[HandTracker.THUMB_IP]
        thumb_mcp = landmarks[HandTracker.THUMB_MCP]

        # 使用距离判断拇指
        tip_to_mcp = self._dist(thumb_tip, thumb_mcp)
        ip_to_mcp = self._dist(thumb_ip, thumb_mcp)

        if tip_to_mcp > ip_to_mcp * 1.1:
            fingers.append(1)
        else:
            fingers.append(0)

        # 其他四指：比较指尖和PIP的Y坐标
        finger_ids = [
            (HandTracker.INDEX_TIP, HandTracker.INDEX_PIP),
            (HandTracker.MIDDLE_TIP, HandTracker.MIDDLE_PIP),
            (HandTracker.RING_TIP, HandTracker.RING_PIP),
            (HandTracker.PINKY_TIP, HandTracker.PINKY_PIP),
        ]

        for tip_idx, pip_idx in finger_ids:
            tip = landmarks[tip_idx]
            pip = landmarks[pip_idx]

            # 手指伸直：指尖Y < PIP的Y（指尖在上方/更高）
            if tip[1] < pip[1]:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers  # [thumb, index, middle, ring, pinky]

    def _is_palm_extended(self, fingers):
        """
        检测手掌是否张开
        条件：食指+中指+无名指+小指都伸展（至少4指）
        """
        # 食指+中指+无名指+小指都伸展
        if fingers[1] and fingers[2] and fingers[3] and fingers[4]:
            return True
        return False

    def _is_only_index_extended(self, landmarks):
        """
        检测是否只有食指伸展（改进版 v5.6）
        使用指尖到 MCP 的距离来判断是否伸直，不依赖 Y 坐标方向
        """
        # 计算食指到 MCP 的距离
        index_tip = landmarks[HandTracker.INDEX_TIP]
        index_mcp = landmarks[HandTracker.INDEX_MCP]
        index_len = self._dist(index_tip, index_mcp)

        # 检查其他手指
        finger_ids = [
            (HandTracker.THUMB_TIP, HandTracker.THUMB_MCP),
            (HandTracker.MIDDLE_TIP, HandTracker.MIDDLE_MCP),
            (HandTracker.RING_TIP, HandTracker.RING_MCP),
            (HandTracker.PINKY_TIP, HandTracker.PINKY_MCP),
        ]

        extended_count = 0
        for tip_idx, mcp_idx in finger_ids:
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            # 计算该手指到 MCP 的距离
            tip_len = self._dist(tip, mcp)
            # 如果接近食指长度（>55%），认为该手指也伸直了
            if tip_len > index_len * 0.55:
                extended_count += 1

        # 允许最多2根其他手指轻微伸展
        return extended_count <= 2

    def _get_index_direction(self, landmarks, fingers):
        """
        获取食指的指向方向
        优化版：优先判断偏移量更大的方向
        """
        # 如果不是单指手势，不检测方向
        if not self._is_only_index_extended(landmarks):
            return None

        index_tip = landmarks[HandTracker.INDEX_TIP]
        wrist = landmarks[HandTracker.WRIST]
        index_mcp = landmarks[HandTracker.INDEX_MCP]

        # 计算相对位移（指尖相对于手腕）
        dx = index_tip[0] - wrist[0]
        dy = index_tip[1] - wrist[1]

        # 计算食指本身的长度
        finger_len = self._dist(index_tip, index_mcp)

        # 如果手太小，不检测
        if finger_len < 30:
            return None

        # 归一化判断阈值（40%，提高灵敏度）
        threshold = finger_len * 0.4

        # 计算绝对值
        abs_dx = abs(dx)
        abs_dy = abs(dy)

        # 优先判断偏移量更大的方向
        # 规则：
        # 1. 如果 dy 超过阈值，优先判断上下（因为向上向下是主要方向）
        # 2. 否则判断水平方向更强的那个
        if abs_dy > threshold and abs_dy >= abs_dx:
            # dy 更大，优先判断上下
            if dy < 0:
                return self.GESTURE_POINT_UP     # 向上 = 音量+
            else:
                return self.GESTURE_POINT_DOWN  # 向下 = 音量-
        elif abs_dx > threshold:
            # dx 更大（或 dx 超过阈值但 dy 没超过）
            if dx > 0:
                return self.GESTURE_POINT_RIGHT  # 向右 = 下一首
            else:
                return self.GESTURE_POINT_LEFT   # 向左 = 上一首
        elif abs_dy > threshold:
            # 只有 dy 超过阈值（即使 dy < dx）
            if dy < 0:
                return self.GESTURE_POINT_UP
            else:
                return self.GESTURE_POINT_DOWN

        return None

    def _dist(self, p1, p2):
        """计算两点距离"""
        return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

    def is_gesture_available(self):
        """检查手势是否可用"""
        return self.gesture_cooldown <= 0

    def trigger_cooldown(self):
        """触发手势冷却"""
        self.gesture_cooldown = 20  # 约0.7秒（30fps）

    def reset(self):
        """重置识别器状态"""
        self.tracker.reset()
        self.gesture_history.clear()
        self.current_gesture = self.GESTURE_NONE
        self.gesture_cooldown = 0


def get_gesture_name(gesture):
    """获取手势的名称"""
    gesture_names = {
        'none': '无',
        'palm': '张开 - 暂停/播放',
        'point_right': '向右 - 下一首',
        'point_left': '向左 - 上一首',
        'point_up': '向上 - 音量+',
        'point_down': '向下 - 音量-',
    }
    return gesture_names.get(gesture, '未知')


def get_gesture_icon(gesture):
    """获取手势的图标"""
    gesture_icons = {
        'none': '',
        'palm': '[张开]',
        'point_right': '>>>',
        'point_left': '<<<',
        'point_up': '^^^',
        'point_down': 'vvv',
    }
    return gesture_icons.get(gesture, '')