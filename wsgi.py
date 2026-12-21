import os

from django.core.wsgi import get_wsgi_application


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ramya_boutique.settings")
application = get_wsgi_application()
