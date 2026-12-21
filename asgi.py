import os

from django.core.asgi import get_asgi_application


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ramya_boutique.settings")
application = get_asgi_application()
