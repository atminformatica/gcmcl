from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from core.views import DashboardView
# from core.views import home,teste

from django.conf import settings
from django.conf.urls.static import static

from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),

    path('accounts/', include('allauth.urls')),

    # path('', home, name='home'), 
    # path('teste/', teste, name='teste'),
    path('', DashboardView.as_view(), name='home'), 
     
    path('', include('gcms.urls')),
    path('', include('boletim.urls')),

    path('documentacao/', TemplateView.as_view(template_name='documentacao.html'), name='documentacao'),

]

# if settings.DEBUG:
#     urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
# Funciona tanto em DEV (DEBUG=True) quanto em PRD (DEBUG=False)
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]