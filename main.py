"""
隔空音乐控制器 - 主程序 v5.6
稳定版：修复手势切换、UI布局问题

功能：
- 张开手掌 = 暂停/播放
- 食指向右 = 下一首
- 食指向左 = 上一首
- 食指向上 = 音量+
- 食指向下 = 音量-

修复历史：
v5.6: 修复同手势无法连续触发（如暂停后无法播放）
      修复底部面板布局超出画面范围，操作说明不可见
v5.2: 修复顶部标题与状态文字重叠，底部操作说明消失问题
v5.0: 使用fingersUp()方法，互斥检测手势（解决干扰问题）

作者: 小V
日期: 2026-04-30
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import time
import sys
import os

from gesture_recognizer import GestureRecognizer, get_gesture_name, get_gesture_icon
from music_controller import MusicController
from config import config


class GestureMusicController:
    """隔空音乐控制器主类"""

    # 默认字体大小
    DEFAULT_FONT_SIZE = 28
    SMALL_FONT_SIZE = 20

    def __init__(self, use_gui=True):
        """初始化控制器"""
        self.use_gui = use_gui and self._check_gui_support()

        # 尝试加载字体
        self.font = None
        self.font_paths = [
            "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
            "C:/Windows/Fonts/simhei.ttf",    # 黑体
            "C:/Windows/Fonts/simsun.ttc",    # 宋体
        ]
        for font_path in self.font_paths:
            if os.path.exists(font_path):
                try:
                    self.font = ImageFont.truetype(font_path, self.DEFAULT_FONT_SIZE)
                    print(f"[INFO] 中文字体已加载: {font_path}")
                    break
                except:
                    continue

        if not self.font:
            self.font = ImageFont.load_default()
            print("[WARNING] 未找到中文字体，将使用默认字体")

        # 加载小字体（用于底部面板，避免文字超出画面）
        self.small_font = None
        for font_path in self.font_paths:
            if os.path.exists(font_path):
                try:
                    self.small_font = ImageFont.truetype(font_path, self.SMALL_FONT_SIZE)
                    break
                except:
                    continue
        if not self.small_font:
            self.small_font = ImageFont.load_default()

        if self.use_gui:
            print("=" * 50)
            print("    手势音乐控制器")
            print("=" * 50)
            print()
        else:
            print("[INFO] No GUI support, running in terminal mode")

        # 初始化摄像头
        self.cap = self._init_camera()

        # 初始化手势识别器
        self.gesture_recognizer = GestureRecognizer()

        # 初始化音乐控制器
        self.music_controller = MusicController()

        # 界面相关
        if self.use_gui:
            self.window_name = "手势音乐控制器"
            cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(self.window_name, 1200, 600)

        # FPS计算
        self.prev_time = time.time()
        self.fps = 0

        # 状态消息
        self.action_message = ""
        self.action_time = 0

        # 上一首歌曲
        self.prev_song = None

        # 运行状态
        self.is_running = True

        # 上一手势
        self.prev_gesture = None

    def _check_gui_support(self):
        """检查OpenCV是否支持GUI"""
        try:
            test_img = np.zeros((100, 100, 3), dtype=np.uint8)
            cv2.imshow("test", test_img)
            cv2.waitKey(1)
            cv2.destroyWindow("test")
            return True
        except:
            return False

    def _init_camera(self):
        """初始化摄像头"""
        cap = cv2.VideoCapture(config.camera_index)

        if not cap.isOpened():
            print("[ERROR] 无法打开摄像头!")
            sys.exit(1)

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.camera_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.camera_height)
        cap.set(cv2.CAP_PROP_FPS, config.camera_fps)

        print(f"[INFO] 摄像头: {config.camera_width}x{config.camera_height} @ {config.camera_fps}fps")

        return cap

    def run(self):
        """主循环"""
        print("[INFO] 按 'Q' 或 'ESC' 退出程序")
        print()

        while self.is_running:
            # 读取摄像头帧
            ret, frame = self.cap.read()

            if not ret:
                print("[ERROR] 无法读取摄像头画面")
                break

            # 镜像翻转
            if config.camera_mirror:
                frame = cv2.flip(frame, 1)

            # 处理帧，识别手势
            frame, gesture, hands_data = self.gesture_recognizer.process(frame)

            # 更新FPS
            self._update_fps()

            # 处理手势命令
            if gesture != 'none' and gesture != self.prev_gesture:
                if self.gesture_recognizer.is_gesture_available():
                    action = self.music_controller.handle_gesture(gesture)
                    if action:
                        self.action_message = action
                        self.action_time = time.time()
                        self.gesture_recognizer.trigger_cooldown()

            # 检测切歌
            self._check_track_change()

            # 更新手势（手势消失时重置，允许同手势再次触发）
            if gesture != 'none':
                self.prev_gesture = gesture
            else:
                self.prev_gesture = None

            if self.use_gui:
                # GUI模式
                try:
                    display_frame = self._create_ui(frame, gesture, hands_data)
                    cv2.imshow(self.window_name, display_frame)
                except cv2.error:
                    # 窗口已关闭
                    self.is_running = False
                    break

                key = cv2.waitKey(1) & 0xFF
            else:
                # 终端模式
                self._print_status(gesture, hands_data)
                key = 0

            if key == ord('q') or key == ord('Q') or key == 27:
                self.is_running = False

        # 清理
        self.cleanup()
        print("[INFO] 程序已退出")

    def _update_fps(self):
        """更新FPS计算"""
        current_time = time.time()
        if current_time - self.prev_time > 0:
            self.fps = 1.0 / (current_time - self.prev_time)
        self.prev_time = current_time

    def _check_track_change(self):
        """检测切歌事件"""
        status = self.music_controller.get_status()
        current_song = status['current_song']

        if current_song != self.prev_song and self.prev_song is not None:
            self.action_message = f"当前: {current_song[:25]}..." if len(current_song) > 25 else f"当前: {current_song}"
            self.action_time = time.time()

        self.prev_song = current_song

    def _print_status(self, gesture, hands_data):
        """打印状态到终端"""
        status = self.music_controller.get_status()

        print("\033[2J\033[H")
        print("=" * 50)
        print("    手势音乐控制器")
        print("=" * 50)
        print()
        print(f"  FPS: {int(self.fps)}")
        print(f"  手势: {get_gesture_icon(gesture)} {get_gesture_name(gesture)}")
        print()
        print(f"  歌曲: {status['current_song'] or '无音乐'}")
        print(f"  状态: {'播放中' if status['is_playing'] else '已暂停'}")
        print(f"  曲目: {status['current_index']}/{status['total_songs']}")
        print(f"  音量: {status['volume']}%")
        print()
        print("-" * 50)
        print("  控制说明:")
        print("  张开手掌 = 暂停/播放")
        print("  向左/右 = 上一首/下一首")
        print("  向上/下 = 音量+/-")
        print("-" * 50)
        print()

        if not hands_data:
            print("  [请将手放入摄像头视野]")
        if self.action_message and (time.time() - self.action_time < 2):
            print(f"  操作: {self.action_message}")

    def _create_ui(self, frame, gesture, hands_data=None):
        """创建简洁的UI界面 - 基于实际画面宽度布局"""
        h, w = frame.shape[:2]
        sf = self.small_font  # 小字体
        bf = self.font         # 大字体

        # 创建主画面
        display = frame.copy()

        # === 顶部状态栏 ===
        bar_h = 50
        overlay = display.copy()
        cv2.rectangle(overlay, (0, 0), (w, bar_h), (15, 15, 35), -1)
        cv2.addWeighted(overlay, 0.85, display, 0.15, 0, display)

        # === 底部信息面板 ===
        panel_h = 100
        panel_y = h - panel_h
        overlay = display.copy()
        cv2.rectangle(overlay, (0, panel_y), (w, h), (15, 15, 35), -1)
        cv2.addWeighted(overlay, 0.9, display, 0.1, 0, display)

        # === 转换为PIL统一绘制所有文本 ===
        pil_img = Image.fromarray(cv2.cvtColor(display, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)

        # 获取音乐状态
        status = self.music_controller.get_status()

        # --- 顶部状态栏 ---
        # FPS - 左上角
        draw.text((10, 12), f"FPS: {int(self.fps)}", font=sf, fill=(100, 255, 100))

        # 标题 - 中间偏左（向左移约3个字宽度）
        title = "手势音乐控制器"
        title_bbox = draw.textbbox((0, 0), title, font=bf)
        title_w = title_bbox[2] - title_bbox[0]
        title_x = (w - title_w) // 2 - title_w // 2
        draw.text((title_x, 10), title, font=bf, fill=(255, 255, 255))

        # 手势状态 - 顶部右侧
        gesture_icon = get_gesture_icon(gesture)
        gesture_text = get_gesture_name(gesture)
        if gesture != 'none':
            st_text = f"{gesture_icon} {gesture_text}"
            st_color = (100, 255, 255)
        else:
            st_text = "等待手势..."
            st_color = (150, 150, 150)
        st_bbox = draw.textbbox((0, 0), st_text, font=sf)
        st_w = st_bbox[2] - st_bbox[0]
        draw.text((w - st_w - 10, 12), st_text, font=sf, fill=st_color)

        # === 底部面板（两行布局，基于 w 计算）===
        # 第一行(y+10): 左=音乐状态 | 右=操作说明
        # 第二行(y+40): 左=音量曲目   | 右=按Q退出

        song_name = status['current_song'] or "无音乐"
        if len(song_name) > 15:
            song_name = song_name[:12] + "..."

        play_icon = "▶" if status['is_playing'] else "||"
        play_color = (100, 255, 100) if status['is_playing'] else (150, 150, 150)

        # 第一行左：播放状态
        draw.text((15, panel_y + 10), f"{play_icon} {song_name}",
                  font=sf, fill=play_color)

        # 第一行右：操作说明
        help_line1 = "张开手掌=暂停/播放  左右=切歌  上下=音量"
        help_bbox = draw.textbbox((0, 0), help_line1, font=sf)
        help_w = help_bbox[2] - help_bbox[0]
        draw.text((w - help_w - 15, panel_y + 10), help_line1,
                  font=sf, fill=(255, 200, 100))

        # 第二行左：曲目和音量
        draw.text((15, panel_y + 38),
                  f"曲目: {status['current_index']}/{status['total_songs']}  音量: {status['volume']}%",
                  font=sf, fill=(200, 200, 200))

        # 第二行右：手势实时指示
        if gesture != 'none':
            if gesture == 'palm':
                gt = ">>> 暂停/播放"
                gc = (255, 100, 100)
            elif gesture == 'point_left':
                gt = "<<< 上一首"
                gc = (0, 200, 255)
            elif gesture == 'point_right':
                gt = "下一首 >>>"
                gc = (0, 200, 255)
            elif gesture == 'point_up':
                gt = "^^^ 音量+"
                gc = (100, 255, 100)
            elif gesture == 'point_down':
                gt = "vvv 音量-"
                gc = (100, 255, 100)
            else:
                gt = ""
                gc = (180, 180, 180)
            if gt:
                gt_bbox = draw.textbbox((0, 0), gt, font=sf)
                gt_w = gt_bbox[2] - gt_bbox[0]
                draw.text((w - gt_w - 15, panel_y + 38), gt, font=sf, fill=gc)
        else:
            exit_text = "按 Q 退出"
            ex_bbox = draw.textbbox((0, 0), exit_text, font=sf)
            ex_w = ex_bbox[2] - ex_bbox[0]
            draw.text((w - ex_w - 15, panel_y + 38), exit_text,
                      font=sf, fill=(120, 120, 120))

        # 第三行：分隔线
        draw.line([(15, panel_y + 68), (w - 15, panel_y + 68)],
                  fill=(60, 60, 80), width=1)

        # === 操作反馈（顶部状态栏下方）===
        if self.action_message and (time.time() - self.action_time < 2):
            alpha = max(0, 1 - (time.time() - self.action_time) / 2)
            feedback_text = f">> {self.action_message}"

            overlay = display.copy()
            fb_bbox = draw.textbbox((0, 0), feedback_text, font=bf)
            fb_w = fb_bbox[2] - fb_bbox[0]
            fb_h = fb_bbox[3] - fb_bbox[1]
            cv2.rectangle(overlay,
                         (w//2 - fb_w//2 - 20, bar_h + 5),
                         (w//2 + fb_w//2 + 20, bar_h + fb_h + 18),
                         (0, 150, 0), -1)
            cv2.addWeighted(overlay, alpha * 0.7, display, 1 - alpha * 0.7, 0, display)

            pil_img = Image.fromarray(cv2.cvtColor(display, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            draw.text((w//2 - fb_w//2, bar_h + 8), feedback_text,
                      font=bf, fill=(255, 255, 255))

        # === 没有检测到手时的提示 ===
        if not hands_data:
            hint_text = "请将手放入画面中..."
            ht_bbox = draw.textbbox((0, 0), hint_text, font=bf)
            ht_w = ht_bbox[2] - ht_bbox[0]
            ht_h = ht_bbox[3] - ht_bbox[1]
            ht_x = (w - ht_w) // 2
            ht_y = h // 2 - 30

            overlay = display.copy()
            cv2.rectangle(overlay,
                         (ht_x - 20, ht_y - 15),
                         (ht_x + ht_w + 20, ht_y + ht_h + 5),
                         (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.6, display, 0.4, 0, display)

            pil_img = Image.fromarray(cv2.cvtColor(display, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            draw.text((ht_x, ht_y), hint_text, font=bf, fill=(255, 255, 0))

        display = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        return display

    def cleanup(self):
        """清理资源"""
        print("[INFO] 正在清理资源...")

        if self.cap:
            self.cap.release()

        if self.use_gui:
            try:
                cv2.destroyAllWindows()
            except:
                pass

        self.music_controller.cleanup()


def main():
    """主函数"""
    try:
        controller = GestureMusicController()
        controller.run()
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断程序")
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            cv2.destroyAllWindows()
        except:
            pass


if __name__ == "__main__":
    main()
