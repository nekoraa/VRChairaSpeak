# services/osc_service.py
from pythonosc import udp_client
from config import VRC_IP, VRC_PORT, CHATBOX_ADDRESS

class OSCService:
    def __init__(self):
        self.client = udp_client.SimpleUDPClient(VRC_IP, VRC_PORT)

    def send_message(self, text: str):
        """发送文本到 VRChat Chatbox"""
        try:
            # 第二个参数 True 表示立即发送/显示
            self.client.send_message(CHATBOX_ADDRESS, [text, True])
            print(f"VRChat Sent: {text}")
        except Exception as e:
            print(f"OSC Error: {e}")