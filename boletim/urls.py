from django.urls import path
from . import views

urlpatterns = [
    path('boletim/list/', views.BoletimListView.as_view(), name='boletim_list'),
    path('boletim/create/', views.BoletimIniciarView.as_view(), name='boletim_create'),
    path('boletim/<int:pk>/detail/', views.BoletimDetailView.as_view(), name='boletim_detail'),
    path('boletim/<int:pk>/update/', views.BoletimUpdateView.as_view(), name='boletim_update'),
    path('boletim/<int:pk>/delete/', views.BoletimDeleteView.as_view(), name='boletim_delete'),
    path('boletim/<int:pk>/cancelar/', views.BoletimCancelarView.as_view(), name='boletim_cancelar'),

    path('<int:pk>/guarnicao/modal/', views.BoletimGuarnicaoModalView.as_view(), name='boletim_guarnicao_modal'),
    path('<int:pk>/guarnicao/adicionar/<int:gcm_id>/', views.BoletimGuarnicaoAdicionarView.as_view(), name='boletim_guarnicao_adicionar'),
    path('<int:pk>/guarnicao/remover/<int:gcm_id>/', views.BoletimGuarnicaoRemoverView.as_view(), name='boletim_guarnicao_remover'),

    # Rotas HTMX de Envolvidos
    path('<int:pk>/envolvidos/modal/', views.BoletimEnvolvidoModalView.as_view(), name='boletim_envolvido_modal'),
    path('<int:pk>/envolvidos/form/', views.BoletimEnvolvidoFormView.as_view(), name='boletim_envolvido_form'),
    path('<int:pk>/envolvidos/remover/<int:envolvimento_id>/', views.BoletimEnvolvidoRemoverView.as_view(), name='boletim_envolvido_remover'),
    # Rotas htmx de veiculos
    path('<int:pk>/veiculos/modal/', views.BoletimVeiculoModalView.as_view(), name='boletim_veiculo_modal'),
    path('<int:pk>/veiculos/form/', views.BoletimVeiculoFormView.as_view(), name='boletim_veiculo_form'),
    path('<int:pk>/veiculos/remover/<int:veiculo_associado_id>/', views.BoletimVeiculoRemoverView.as_view(), name='boletim_veiculo_remover'),

    path('boletim/<int:pk>/pdf/', views.BulletinPDFView.as_view(), name='bulletin_pdf'),

    path('htmx/buscar-cep/', views.BuscarCepHTMXView.as_view(), name='htmx_buscar_cep'),

]