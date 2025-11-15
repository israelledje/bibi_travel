from channels.routing import ProtocolTypeRouter, URLRouter
from django.urls import path
from b_services.consumers import ServiceNotificationConsumer
from b_services.middleware import TokenAuthMiddlewareStack

application = ProtocolTypeRouter({
    'websocket': TokenAuthMiddlewareStack(
        URLRouter([
            path('ws/services/notifications/', ServiceNotificationConsumer.as_asgi()),
        ])
    ),
}) 