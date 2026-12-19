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

    # Rotas HTMX de Termo de Compromisso e Mídias (Fotos/Vídeos)
    path('htmx/termo-midia/aceitar/', views.AceitarTermoMidiaView.as_view(), name='htmx_aceitar_termo_midia'),
    path('<int:pk>/midias/adicionar/', views.BoletimMidiaAdicionarView.as_view(), name='boletim_midia_adicionar'),
    path('<int:pk>/midias/remover/<int:midia_id>/', views.BoletimMidiaRemoverView.as_view(), name='boletim_midia_remover'),
    path('<int:pk>/envolvidos/<int:envolvido_id>/fotos/modal/', views.EnvolvidoFotoModalView.as_view(), name='envolvido_foto_modal'),
    path('<int:pk>/envolvidos/<int:envolvido_id>/fotos/adicionar/', views.EnvolvidoFotoAdicionarView.as_view(), name='envolvido_foto_adicionar'),
    path('<int:pk>/envolvidos/<int:envolvido_id>/fotos/remover/<int:foto_id>/', views.EnvolvidoFotoRemoverView.as_view(), name='envolvido_foto_remover'),

    # Consulta de Suspeitos / envolvidos como AUTOR em boletins
    path('reconhecimento/', views.ReconhecimentoSuspeitosView.as_view(), name='reconhecimento_suspeitos'),
    path('reconhecimento/<int:envolvido_id>/detalhes/', views.ReconhecimentoDetalheModalView.as_view(), name='reconhecimento_detalhe_modal'),
     # Consulta Rápida de Veículos (Placa / Chassi / Motor)
    path('veiculos/consulta/', views.ConsultaVeiculoView.as_view(), name='consulta_veiculos'),
    # pegar endereco pelas coordenadas gps
    path('htmx/gps-endereco/', views.BuscarEnderecoGpsView.as_view(), name='htmx_gps_endereco'),

]