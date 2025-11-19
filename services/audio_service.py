# services/audio_service.py
import queue
import threading
import pyaudio
import dashscope
from dashscope.audio.asr import TranslationRecognizerRealtime, TranslationRecognizerCallback
from PyQt6.QtCore import QObject, pyqtSignal
from services.osc_service import OSCService

class AudioHelper:
    """辅助类：获取麦克风列表"""
    @staticmethod
    def get_input_devices():
        devices = {}
        p = pyaudio.PyAudio()
        try:
            info = p.get_host_api_info_by_index(0)
            numdevices = info.get('deviceCount')
            for i in range(0, numdevices):
                device_info = p.get_device_info_by_host_api_device_index(0, i)
                if (device_info.get('maxInputChannels')) > 0:
                    devices[device_info.get('name')] = i
        finally:
            p.terminate()
        return devices

class Worker(QObject):
    """
    后台工作线程：处理录音和 DashScope API 调用
    """
    translation_update = pyqtSignal(str)
    status_update = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.is_running = False
        self.translator = None
        self.audio_queue = queue.Queue()
        self.mic = None
        self.stream = None
        self.osc_service = OSCService()  # 初始化 OSC 服务

    def _audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio 非阻塞回调"""
        if self.is_running:
            self.audio_queue.put(in_data)
        return (None, pyaudio.paContinue)

    def run(self):
        self.is_running = True
        try:
            dashscope.api_key = self.settings['api_key']

            # --- 内部回调类 ---
            class QtCallback(TranslationRecognizerCallback):
                def __init__(self, worker_instance):
                    super().__init__()
                    self.worker = worker_instance
                    self.send_timer = None
                    self.debounce_delay = 0.75

                def on_event(self, request_id, transcription_result, translation_result, usage):
                    if translation_result:
                        target_lang = self.worker.settings['target_lang_code']
                        translated_text = translation_result.get_translation(target_lang).text

                        self.worker.translation_update.emit(translated_text)

                        # 防抖动发送 OSC
                        if self.send_timer:
                            self.send_timer.cancel()

                        self.send_timer = threading.Timer(
                            self.debounce_delay,
                            self.send_to_vrchat,
                            args=[translated_text]
                        )
                        self.send_timer.start()

                def send_to_vrchat(self, text_to_send):
                    if text_to_send and self.worker.is_running:
                        self.worker.osc_service.send_message(text_to_send)

                def on_error(self, request_id, code, message):
                    self.worker.error_occurred.emit(f"ASR错误: {code} - {message}")

                def stop(self):
                    if self.send_timer:
                        self.send_timer.cancel()

            # 1. 初始化识别器
            translation_params = {
                "model": "gummy-realtime-v1",
                "format": "pcm",
                "sample_rate": self.settings['sample_rate'],
                "transcription_enabled": True,
                "translation_enabled": True,
                "translation_target_languages": [self.settings['target_lang_code']],
                "callback": QtCallback(self)
            }
            if self.settings['source_lang_code'] != 'auto':
                translation_params['source_lang'] = self.settings['source_lang_code']

            self.translator = TranslationRecognizerRealtime(**translation_params)

            # 2. 初始化音频流
            self.mic = pyaudio.PyAudio()
            self.stream = self.mic.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.settings['sample_rate'],
                input=True,
                input_device_index=self.settings['mic_index'],
                frames_per_buffer=int(self.settings['sample_rate'] / 10),
                stream_callback=self._audio_callback
            )

            self.status_update.emit(f"正在监听... ({self.settings['mic_name']})")

            # 3. 启动
            self.translator.start()
            self.stream.start_stream()

            # 4. 数据搬运循环
            while self.is_running:
                try:
                    audio_data = self.audio_queue.get(timeout=0.1)
                    if audio_data:
                        self.translator.send_audio_frame(audio_data)
                except queue.Empty:
                    continue
                except Exception as e:
                    self.error_occurred.emit(f"发送音频数据失败: {e}")
                    break

        except Exception as e:
            self.error_occurred.emit(f"运行时错误: {e}")

        finally:
            self.cleanup()

    def stop(self):
        self.is_running = False

    def cleanup(self):
        print("正在清理资源...")
        if self.stream:
            try:
                if self.stream.is_active():
                    self.stream.stop_stream()
                self.stream.close()
            except Exception: pass
            finally: self.stream = None

        if self.mic:
            try: self.mic.terminate()
            except Exception: pass
            finally: self.mic = None

        if self.translator:
            try:
                if hasattr(self.translator.callback, 'stop'):
                    self.translator.callback.stop()
                self.translator.stop()
            except Exception: pass
            finally: self.translator = None

        print("资源清理完毕")
        self.finished.emit()