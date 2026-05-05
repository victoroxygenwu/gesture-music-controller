"""
手势识别测试脚本 v5.6
用于验证手势识别逻辑是否正确
修复：向下手势无法识别的问题
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from hand_tracker import HandTracker

# 关键点索引
WRIST = 0
THUMB_TIP = 4
THUMB_IP = 3
THUMB_MCP = 2
INDEX_TIP = 8
INDEX_PIP = 6
INDEX_MCP = 5
MIDDLE_TIP = 12
MIDDLE_PIP = 10
MIDDLE_MCP = 9
RING_TIP = 16
RING_PIP = 14
RING_MCP = 13
PINKY_TIP = 20
PINKY_PIP = 18
PINKY_MCP = 17

# 中文字体路径
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"


def dist(p1, p2):
    """计算两点距离"""
    return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)


def fingers_up(landmarks):
    """
    检测每根手指是否伸直
    使用 Y 坐标比较法：指尖 Y < PIP Y = 手指伸展
    """
    fingers = []

    # 拇指：使用距离判断
    thumb_tip = landmarks[THUMB_TIP]
    thumb_ip = landmarks[THUMB_IP]
    thumb_mcp = landmarks[THUMB_MCP]

    tip_to_mcp = dist(thumb_tip, thumb_mcp)
    ip_to_mcp = dist(thumb_ip, thumb_mcp)

    if tip_to_mcp > ip_to_mcp * 1.1:
        fingers.append(1)
    else:
        fingers.append(0)

    # 其他四指：比较指尖和PIP的Y坐标
    finger_ids = [
        (INDEX_TIP, INDEX_PIP),
        (MIDDLE_TIP, MIDDLE_PIP),
        (RING_TIP, RING_PIP),
        (PINKY_TIP, PINKY_PIP),
    ]

    for tip_idx, pip_idx in finger_ids:
        tip = landmarks[tip_idx]
        pip = landmarks[pip_idx]

        # 手指伸直：指尖Y < PIP的Y
        if tip[1] < pip[1]:
            fingers.append(1)
        else:
            fingers.append(0)

    return fingers


def is_palm_extended(fingers):
    """检测手掌是否张开（4+指伸展）"""
    if fingers[1] and fingers[2] and fingers[3] and fingers[4]:
        return True
    return False


def is_only_index_extended(landmarks):
    """
    检测是否只有食指伸展（v5.6 改进版）
    使用指尖到 MCP 的距离来判断，不依赖 Y 坐标方向
    解决：食指向下时 Y 坐标比较法失效的问题
    """
    # 计算食指指尖到 MCP 的距离（作为基准）
    index_tip = landmarks[INDEX_TIP]
    index_mcp = landmarks[INDEX_MCP]
    index_len = dist(index_tip, index_mcp)

    # 检查其他四根手指
    finger_ids = [
        (THUMB_TIP, THUMB_MCP),
        (MIDDLE_TIP, MIDDLE_MCP),
        (RING_TIP, RING_MCP),
        (PINKY_TIP, PINKY_MCP),
    ]

    extended_count = 0
    for tip_idx, mcp_idx in finger_ids:
        tip = landmarks[tip_idx]
        mcp = landmarks[mcp_idx]
        tip_len = dist(tip, mcp)
        # 如果该手指伸展程度接近食指（>55%），认为也伸直了
        if tip_len > index_len * 0.55:
            extended_count += 1

    # 允许最多2根其他手指轻微伸展
    return extended_count <= 2


def get_direction(landmarks):
    """获取食指的指向方向（v5.6：传入 landmarks 而非 fingers）"""
    if not is_only_index_extended(landmarks):
        return None, 0, 0, 0

    index_tip = landmarks[INDEX_TIP]
    wrist = landmarks[WRIST]
    index_mcp = landmarks[INDEX_MCP]

    finger_len = dist(index_tip, index_mcp)
    if finger_len < 30:
        return None, 0, 0, 0

    dx = index_tip[0] - wrist[0]
    dy = index_tip[1] - wrist[1]
    threshold = finger_len * 0.4

    abs_dx = abs(dx)
    abs_dy = abs(dy)

    # 优先判断偏移量更大的方向
    if abs_dy > threshold and abs_dy >= abs_dx:
        # dy 更大，优先判断上下
        if dy < 0:
            return "UP", dx, dy, finger_len
        else:
            return "DOWN", dx, dy, finger_len
    elif abs_dx > threshold:
        # dx 更大
        if dx > 0:
            return "RIGHT", dx, dy, finger_len
        else:
            return "LEFT", dx, dy, finger_len
    elif abs_dy > threshold:
        # 只有 dy 超过阈值
        if dy < 0:
            return "UP", dx, dy, finger_len
        else:
            return "DOWN", dx, dy, finger_len

    return None, dx, dy, finger_len


def recognize_gesture(landmarks):
    """识别手势"""
    fingers = fingers_up(landmarks)
    extended_count = sum(fingers)
    finger_names = ["拇指", "食指", "中指", "无名指", "小指"]

    # 构建手指状态字符串
    fingers_str = " ".join([f"{n[0]}:{'↑' if f else '↓'}" for n, f in zip(finger_names, fingers)])

    # 张开手掌检测（仍用 fingers_up，因为张开手掌时所有手指都朝上）
    if is_palm_extended(fingers):
        return f"【张开手掌】 {fingers_str}", (255, 100, 100)

    # 单指方向检测（改用 landmarks 版本）
    direction, dx, dy, finger_len = get_direction(landmarks)

    if direction:
        if direction == "UP":
            return f"【单指向上】 {fingers_str} [dy={dy:.0f},dx={dx:.0f}]", (100, 200, 255)
        elif direction == "DOWN":
            return f"【单指向下】 {fingers_str} [dy={dy:.0f},dx={dx:.0f}]", (100, 150, 255)
        elif direction == "RIGHT":
            return f"【单指向右】 {fingers_str} [dx={dx:.0f},dy={dy:.0f}]", (0, 200, 255)
        elif direction == "LEFT":
            return f"【单指向左】 {fingers_str} [dx={dx:.0f},dy={dy:.0f}]", (0, 200, 255)

    return f"【无】 {fingers_str} [dx={dx:.0f},dy={dy:.0f}]", (150, 150, 150)


def draw_text(img, text, position, font_size=24, color=(255, 255, 255)):
    """使用PIL在图像上绘制中文文本"""
    img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)

    try:
        font = ImageFont.truetype(FONT_PATH, font_size)
    except:
        font = ImageFont.load_default()

    draw.text(position, text, font=font, fill=color)
    img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

    return img


def main():
    """主函数"""
    print("=" * 60)
    print("    手势识别测试 v5.6")
    print("=" * 60)
    print()
    print("测试手势：")
    print("  1. 张开手掌（4+指伸展）= 暂停/播放")
    print("  2. 单指向左/右/上/下（食指为主）= 控制音乐")
    print()
    print("按 Q 退出")
    print()

    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    tracker = HandTracker()

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 镜像翻转
        frame = cv2.flip(frame, 1)

        # 检测手部
        results = tracker.process_frame(frame)
        hands_data = tracker.get_landmarks(results, frame.shape)

        # 绘制手部
        frame = tracker.draw_landmarks(frame, hands_data)

        # 识别手势
        if hands_data:
            landmarks = hands_data[0]['landmarks_smoothed']
            gesture, color = recognize_gesture(landmarks)

            # 顶部显示手势
            frame = draw_text(frame, gesture, (10, 20), font_size=24, color=color)

        # 底部提示
        frame = draw_text(frame, "Q=退出", (10, frame.shape[0] - 35), font_size=20, color=(150, 150, 150))

        # 添加分隔线
        h, w = frame.shape[:2]
        cv2.line(frame, (0, h - 50), (w, h - 50), (80, 80, 80), 1)

        # 显示
        cv2.imshow("Gesture Test v5.6", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()