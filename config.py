"""
配置加载模块
从 config.yaml 加载所有配置参数
"""
import yaml
import os

class Config:
    """配置管理类"""
    
    def __init__(self, config_path=None):
        if config_path is None:
            # 默认使用项目根目录的 config.yaml
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(current_dir, 'config.yaml')
        
        self._load_config(config_path)
    
    def _load_config(self, config_path):
        """加载YAML配置文件"""
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 摄像头设置
        self.camera_index = config['CAMERA']['index']
        self.camera_width = config['CAMERA']['width']
        self.camera_height = config['CAMERA']['height']
        self.camera_fps = config['CAMERA']['fps']
        self.camera_mirror = config['CAMERA']['mirror']
        
        # MediaPipe设置
        self.max_hands = config['MEDIAPIPE']['max_hands']
        self.min_detection_confidence = config['MEDIAPIPE']['min_detection_confidence']
        self.min_tracking_confidence = config['MEDIAPIPE']['min_tracking_confidence']
        self.model_complexity = config['MEDIAPIPE']['model_complexity']
        self.smoothing_window = config['MEDIAPIPE']['smoothing_window']
        
        # 手势阈值
        self.pinch_distance = config['GESTURE_THRESHOLDS']['pinch_distance']
        self.swipe_threshold = config['GESTURE_THRESHOLDS']['swipe_threshold']
        self.velocity_threshold = config['GESTURE_THRESHOLDS']['velocity_threshold']
        self.palm_direction_threshold = config['GESTURE_THRESHOLDS']['palm_direction_threshold']
        
        # 音乐控制设置
        self.volume_step = config['MUSIC']['volume_step']
        self.seek_step = config['MUSIC']['seek_step']
        self.transition_delay = config['MUSIC']['transition_delay']
        self.gesture_confirm_frames = config['MUSIC']['gesture_confirm_frames']
        self.auto_play = config['MUSIC'].get('auto_play', False)
        
        # 界面设置
        self.window_width = config['UI']['window_width']
        self.window_height = config['UI']['window_height']
        self.camera_display_height = config['UI']['camera_display_height']
        self.font_scale = config['UI']['font_scale']
        self.status_update_interval = config['UI']['status_update_interval']
        
        # 可视化设置
        self.show_skeleton = config['VISUALIZATION']['show_skeleton']
        self.show_landmarks = config['VISUALIZATION']['show_landmarks']
        self.skeleton_color = tuple(config['VISUALIZATION']['skeleton_color'])
        self.active_gesture_color = tuple(config['VISUALIZATION']['active_gesture_color'])
        self.info_panel_alpha = config['VISUALIZATION']['info_panel_alpha']
        
        # 音乐格式
        self.supported_formats = config['SUPPORTED_FORMATS']


# 全局配置实例
config = Config()
