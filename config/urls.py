import re

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_safe
from django.views.static import serve
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.cms_admin import content_admin_site  # NEW

urlpatterns = [
    path("admin/", admin.site.urls),         # full admin (superuser)
    path("cms/", content_admin_site.urls),   # restricted admin for Editors

    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/v1/", include("api.urls")),
    # NEW: Frontend root → serve static index.html
    path(
        "",
        RedirectView.as_view(
            url="/static/index.html",
            permanent=False,
            query_string=True,
        ),
        name="frontend-root",
    ),
]

# Uploaded photos. The site is small and only reads photos, so Django serves
# MEDIA_ROOT itself regardless of DEBUG (GET/HEAD only, one-day cache).
urlpatterns += [
    re_path(
        r"^%s(?P<path>.*)$" % re.escape(settings.MEDIA_URL.lstrip("/")),
        require_safe(cache_control(public=True, max_age=86400)(serve)),
        {"document_root": settings.MEDIA_ROOT},
    ),
]
