from channels.generic.websocket import AsyncWebsocketConsumer
import json

class ServiceNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        if self.user.is_authenticated:
            await self.channel_layer.group_add(
                f"user_{self.user.id}_notifications",
                self.channel_name
            )
            await self.accept()

    async def disconnect(self, close_code):
        if self.user.is_authenticated:
            await self.channel_layer.group_discard(
                f"user_{self.user.id}_notifications",
                self.channel_name
            )

    async def notify_service_update(self, event):
        await self.send(text_data=json.dumps(event["data"])) 