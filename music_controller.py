"""
音乐控制器模块
使用 pygame.mixer 控制音乐播放
"""
import os
import pygame
import time
from config import config


class MusicController:
    """音乐控制器类"""
    
    def __init__(self, music_folder=None):
        """
        初始化音乐控制器
        
        Args:
            music_folder: 音乐文件夹路径，默认为项目下的music文件夹
        """
        # 初始化 pygame mixer
        pygame.mixer.init()
        
        # 设置音乐文件夹
        if music_folder is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            music_folder = os.path.join(current_dir, 'music')
        
        self.music_folder = music_folder
        
        # 加载音乐文件
        self.playlist = self._load_music_files()
        
        # 当前播放状态
        self.current_index = 0
        self.is_playing = False
        self.is_muted = False
        self.volume = 0.7  # 初始音量 70%
        self.is_looped = False
        
        # 歌曲信息
        self.current_song = None
        self.song_duration = 0  # 秒
        self.current_position = 0  # 秒
        
        # 上次状态更新时间
        self.last_update_time = time.time()
        
        # 收藏列表
        self.favorites = set()
        
        # 设置初始音量
        self._set_volume(self.volume)

        # 如果有音乐文件，加载第一首
        if self.playlist:
            self.current_song = os.path.basename(self.playlist[0])

        # 自动播放（如果启用）
        if self.playlist and config.auto_play:
            self.play()
    
    def _load_music_files(self):
        """
        加载音乐文件夹中的所有音乐文件
        
        Returns:
            playlist: 音乐文件路径列表
        """
        playlist = []
        
        if not os.path.exists(self.music_folder):
            print(f"[警告] 音乐文件夹不存在: {self.music_folder}")
            print("[提示] 请在 music/ 文件夹中放入 mp3 或 wav 格式的音乐文件")
            return playlist
        
        for filename in os.listdir(self.music_folder):
            file_ext = os.path.splitext(filename)[1].lower()
            if file_ext in config.supported_formats:
                full_path = os.path.join(self.music_folder, filename)
                playlist.append(full_path)
        
        # 按文件名排序
        playlist.sort()
        
        if playlist:
            print(f"[信息] 已加载 {len(playlist)} 首音乐")
        else:
            print("[警告] 未找到任何音乐文件")
        
        return playlist
    
    def play(self):
        """播放音乐"""
        if not self.playlist:
            return False
        
        try:
            if not pygame.mixer.music.get_busy():
                # 加载并播放
                pygame.mixer.music.load(self.playlist[self.current_index])
                pygame.mixer.music.play()
                self.is_playing = True
                self.last_update_time = time.time()
                self.current_song = os.path.basename(self.playlist[self.current_index])
                print(f"[播放] {self.current_song}")
            return True
        except Exception as e:
            print(f"[错误] 播放失败: {e}")
            return False
    
    def pause(self):
        """暂停播放"""
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.is_playing = False
            print("[暂停]")
    
    def unpause(self):
        """继续播放"""
        pygame.mixer.music.unpause()
        self.is_playing = True
        self.last_update_time = time.time()
        print("[继续]")
    
    def toggle_play_pause(self):
        """切换播放/暂停状态"""
        if self.is_playing:
            self.pause()
        else:
            if pygame.mixer.music.get_busy():
                self.unpause()
            else:
                self.play()
    
    def stop(self):
        """停止播放"""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.current_position = 0
        print("[停止]")
    
    def next_track(self):
        """切换到下一首"""
        if not self.playlist:
            return False
        
        self.current_index = (self.current_index + 1) % len(self.playlist)
        pygame.mixer.music.stop()
        
        if self.is_playing:
            self.play()
        else:
            self.current_song = os.path.basename(self.playlist[self.current_index])
        
        print(f"[切歌] 下一首: {self.current_song}")
        return True
    
    def previous_track(self):
        """切换到上一首"""
        if not self.playlist:
            return False
        
        self.current_index = (self.current_index - 1) % len(self.playlist)
        pygame.mixer.music.stop()
        
        if self.is_playing:
            self.play()
        else:
            self.current_song = os.path.basename(self.playlist[self.current_index])
        
        print(f"[切歌] 上一首: {self.current_song}")
        return True
    
    def volume_up(self, step=None):
        """
        增加音量
        
        Args:
            step: 音量增加步进值，默认从配置文件读取
        """
        if step is None:
            step = config.volume_step
        
        self.volume = min(1.0, self.volume + step / 100)
        self._set_volume(self.volume)
        print(f"[音量] {int(self.volume * 100)}%")
    
    def volume_down(self, step=None):
        """
        减小音量
        
        Args:
            step: 音量减小步进值，默认从配置文件读取
        """
        if step is None:
            step = config.volume_step
        
        self.volume = max(0.0, self.volume - step / 100)
        self._set_volume(self.volume)
        print(f"[音量] {int(self.volume * 100)}%")
    
    def set_volume(self, volume):
        """
        设置音量
        
        Args:
            volume: 音量值 0.0 - 1.0
        """
        self.volume = max(0.0, min(1.0, volume))
        self._set_volume(self.volume)
    
    def _set_volume(self, volume):
        """内部方法：设置 pygame 音量"""
        # pygame 音量范围是 0.0 - 1.0
        pygame.mixer.music.set_volume(volume)
    
    def toggle_mute(self):
        """切换静音状态"""
        if self.is_muted:
            # 取消静音
            pygame.mixer.music.set_volume(self.volume)
            self.is_muted = False
            print(f"[静音] 已取消: {int(self.volume * 100)}%")
        else:
            # 静音
            pygame.mixer.music.set_volume(0)
            self.is_muted = True
            print("[静音] 已静音")
    
    def seek_forward(self, seconds=None):
        """
        快进
        
        Args:
            seconds: 快进秒数，默认从配置文件读取
        """
        if seconds is None:
            seconds = config.seek_step
        
        # pygame.mixer 不支持直接 seek，这里我们通过停止和重新播放来实现
        # 注意：这会导致音乐重新开始
        current_pos = self.get_current_position()
        total_length = self.get_song_length()
        
        if current_pos + seconds < total_length:
            pygame.mixer.music.stop()
            pygame.mixer.music.play(start=current_pos + seconds)
            if not self.is_playing:
                pygame.mixer.music.pause()
            print(f"[快进] {current_pos + seconds}s / {total_length}s")
    
    def seek_backward(self, seconds=None):
        """
        快退
        
        Args:
            seconds: 快退秒数，默认从配置文件读取
        """
        if seconds is None:
            seconds = config.seek_step
        
        current_pos = self.get_current_position()
        
        new_pos = max(0, current_pos - seconds)
        pygame.mixer.music.stop()
        pygame.mixer.music.play(start=new_pos)
        if not self.is_playing:
            pygame.mixer.music.pause()
        print(f"[快退] {new_pos}s")
    
    def seek_to(self, position):
        """
        跳转到指定位置
        
        Args:
            position: 目标位置（秒）
        """
        pygame.mixer.music.stop()
        pygame.mixer.music.play(start=position)
        if not self.is_playing:
            pygame.mixer.music.pause()
        print(f"[跳转] {position}s")
    
    def get_current_position(self):
        """
        获取当前播放位置
        
        Returns:
            position: 当前播放位置（秒）
        """
        if pygame.mixer.music.get_busy():
            # pygame.mixer 没有直接获取位置的API
            # 我们通过计算播放时间来估算
            pass
        
        return 0  # 简化实现
    
    def get_song_length(self):
        """
        获取当前歌曲长度
        
        Returns:
            length: 歌曲长度（秒）
        """
        try:
            import mutagen
            audio = mutagen.File(self.playlist[self.current_index])
            if audio:
                return audio.info.length
        except:
            pass
        return 180  # 默认返回3分钟
    
    def toggle_favorite(self):
        """切换当前歌曲的收藏状态"""
        if self.current_index in self.favorites:
            self.favorites.remove(self.current_index)
            print(f"[收藏] 已取消收藏: {self.current_song}")
            return False
        else:
            self.favorites.add(self.current_index)
            print(f"[收藏] 已收藏: {self.current_song}")
            return True
    
    def is_current_favorited(self):
        """检查当前歌曲是否已收藏"""
        return self.current_index in self.favorites
    
    def get_status(self):
        """
        获取播放状态
        
        Returns:
            status: 状态字典
        """
        return {
            'is_playing': self.is_playing,
            'is_muted': self.is_muted,
            'current_song': self.current_song,
            'current_index': self.current_index + 1,
            'total_songs': len(self.playlist),
            'volume': int(self.volume * 100),
            'is_favorited': self.is_current_favorited(),
        }
    
    def handle_gesture(self, gesture):
        """
        处理手势命令（简化版）

        简化后的手势映射：
        - palm = 暂停/播放（张开手掌）
        - point_left = 上一首
        - point_right = 下一首
        - point_up = 音量+
        - point_down = 音量-
        """
        if gesture == 'palm':
            self.toggle_play_pause()
            return "Play/Pause"
        elif gesture == 'point_left':
            self.previous_track()
            return "Previous"
        elif gesture == 'point_right':
            self.next_track()
            return "Next"
        elif gesture == 'point_up':
            self.volume_up()
            return f"Vol+ ({int(self.volume * 100)}%)"
        elif gesture == 'point_down':
            self.volume_down()
            return f"Vol- ({int(self.volume * 100)}%)"
        return None
    
    def cleanup(self):
        """清理资源"""
        pygame.mixer.music.stop()
        pygame.mixer.quit()
