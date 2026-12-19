from io import BytesIO
import json

from xhtml2pdf import pisa

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.staticfiles import finders
from django.db import transaction
from django.db.models import Q , Count
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import get_template
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import DeleteView, DetailView, ListView, UpdateView

from gcms.models import Gcm

from .forms import (
    BoletimEnvolvimentoForm,
    BoletimForm,
    BoletimMidiaForm,
    BoletimVeiculoForm,
    EnvolvidoForm,
    EnvolvidoFotoForm,
    VeiculoForm,
)
from .models import (
    Boletim,
    BoletimEnvolvimento,
    BoletimMidia,
    BoletimVeiculo,
    Envolvido,
    EnvolvidoFoto,
    TermoAceiteMidia,
    Veiculo,
)

import subprocess

import urllib.request


class BoletimListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Boletim
    template_name = 'boletim_list.html'
    context_object_name = 'boletins'
    paginate_by = 10
    permission_required = 'boletim.view_boletim'

    def dispatch(self, request, *args, **kwargs):
        # Verifica se o usuário logado possui um perfil GCM cadastrado
        gcm_logado = getattr(request.user, 'gcm_profile', None)
        if not gcm_logado:
            messages.error(
                request,
                'Você precisa concluir seu cadastro funcional de GCM !'
            )
            return redirect('gcm_list')

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
            context = super().get_context_data(**kwargs)
            user = self.request.user
            context['e_comando'] = user.is_superuser or user.groups.filter(name__iexact='Comando').exists()
            return context
    
    def get_queryset(self):
        queryset = super().get_queryset()

        # 1. Filtra apenas os boletins onde o usuário logado e se tem cadastrado como GCM
        user = self.request.user        
        
        gcm_logado = getattr(user, 'gcm_profile', None)
        if not gcm_logado:
            return queryset.none()

        tem_permissao = user.is_superuser or user.groups.filter(name__iexact='comando').exists()
        if tem_permissao:
            queryset = (
                            queryset
                            .prefetch_related('envolvimentos', 'veiculos_associados', 'guarnicao')
            )

        else:
            queryset = (
                queryset
                .filter(relatorgcm=gcm_logado)
                .prefetch_related('envolvimentos', 'veiculos_associados', 'guarnicao')
            )

        # 2. Captura e limpa os parâmetros de pesquisa
        pesquisar_nome_envolvido = self.request.GET.get('pesquisar_nome_envolvido', '').strip()
        pesquisar_placa = self.request.GET.get('pesquisar_placa', '').strip()
        pesquisar_numero_boletim = self.request.GET.get('pesquisar_numero_boletim', '').strip()        
        pesquisar = self.request.GET.get('pesquisar', '').strip()

        if pesquisar:
            # Limpa traços/pontos caso o usuário digite placa (ABC-1234) ou CPF (123.456.789-00)
            termo_limpo = pesquisar.replace('-', '').replace('.', '').replace(' ', '')
            queryset = queryset.filter(
            Q(numero_boletim__icontains=pesquisar) |
            Q(numero_reds__icontains=pesquisar) |
            Q(tipificacao_ocorrencia__icontains=pesquisar) |
            Q(endereco_dofato__icontains=pesquisar) |
            Q(bairro_dofato__icontains=pesquisar) |
            Q(envolvidos__nome__icontains=pesquisar) |
            Q(envolvidos__cpf__icontains=termo_limpo) |
            Q(veiculos__placa__icontains=termo_limpo)
        )

        if pesquisar_nome_envolvido:
            queryset = queryset.filter(envolvidos__nome__icontains=pesquisar_nome_envolvido)

        if pesquisar_placa:
            # Remove traço e espaços para bater com o formato salvo no banco (ex: ABC1D23)
            placa_limpa = pesquisar_placa.replace('-', '').replace(' ', '')
            queryset = queryset.filter(veiculos__placa__icontains=placa_limpa)

        if pesquisar_numero_boletim:
            queryset = queryset.filter(numero_boletim__icontains=pesquisar_numero_boletim)
        

        # 3. .distinct() evita repetir o mesmo card se houver 2 envolvidos/veículos parecidos no mesmo BO
        return queryset.distinct()

class BoletimDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Boletim
    permission_required = 'boletim.delete_boletim'
    success_url = reverse_lazy('boletim_list')

    def get(self, request, *args, **kwargs):
        # Impede acesso direto via GET pela URL (exclusão ocorre apenas via POST/DELETE)
        messages.warning(request, 'Ação inválida. Utilize o botão de exclusão na lista de boletins.')
        return redirect('boletim_list')

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        # Se for HTMX, retorna vazio para remover a linha da tabela
        if request.headers.get('HX-Request'):
            return HttpResponse("")
        # Se for formulário tradicional (tela de detalhes), redireciona normalmente
        return super().delete(request, *args, **kwargs)


class BoletimDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Boletim
    template_name = 'boletim_detail.html'
    context_object_name = 'boletim'
    permission_required = 'boletim.view_boletim'
   
    def get_queryset(self):
        user = self.request.user
        queryset = (
            Boletim.objects
            .select_related('relatorgcm', 'coordenar_turno')
            .prefetch_related(
                # 'envolvimentos__envolvido', nao precisa a de baixo ja traz junto
                'envolvimentos__envolvido__fotos',
                'guarnicao',
                'veiculos_associados__veiculo',
                'midias',
            )
        )
        # Superusuário ou grupo Comando acessa qualquer boletim
        if user.is_superuser or user.groups.filter(name__iexact='Comando').exists():
            return queryset

        # se nao existe gcm referente a esse usuario entao retorna vazio
        gcm_logado = getattr(user, 'gcm_profile', None)
        if not gcm_logado:
            return queryset.none()

        # Guarda comum acessa estritamente os boletins em que foi o Relator
        return queryset.filter(relatorgcm=gcm_logado)


class BoletimIniciarView(LoginRequiredMixin, View):
    # Cria o BI em andamento (sem número boletim ainda) e abre direto a tela de edição.
    def get(self, request, *args, **kwargs):
        gcm_logado = getattr(request.user, 'gcm_profile', None)

        boletim = Boletim.objects.create(
            status='EM_ANDAMENTO',
            data_hora_inicio=timezone.now(),
            relatorgcm=gcm_logado,
            relator_ocupacao_atual=gcm_logado.ocupacao_atual if gcm_logado else '',
            relator_documento=gcm_logado.matricula if gcm_logado else '',
        )
        return redirect('boletim_update', pk=boletim.pk)

class BoletimUpdateView(LoginRequiredMixin, UpdateView):
    model = Boletim
    form_class = BoletimForm
    template_name = 'boletim_update.html'
    permission_required = 'boletim.change_boletim'
    success_url = reverse_lazy('boletim_list')
    

    def dispatch(self, request, *args, **kwargs):
        # Verifica se o usuário logado possui um perfil GCM cadastrado
        gcm_logado = getattr(request.user, 'gcm_profile', None)
        if not gcm_logado:
            messages.error(
                request,
                'Você precisa concluir seu cadastro funcional de GCM antes de lavrar um Boletim de Ocorrência.'
            )
            return redirect('gcm_list')

        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        gcm_logado = getattr(self.request.user, 'gcm_profile', None)
        if not gcm_logado:
            return Boletim.objects.none()

        # Só permite editar se estiver EM_ANDAMENTO e pertencer ao GCM logado
        return super().get_queryset().filter(
            relatorgcm=gcm_logado,
            status='EM_ANDAMENTO'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['envolvimentos'] = self.object.envolvimentos.select_related('envolvido').all()
        context['veiculos_associados'] = self.object.veiculos_associados.select_related('veiculo').all()
        
        gcm_logado = getattr(self.request.user, 'gcm_profile', None)
        context['termo_aceito'] = TermoAceiteMidia.objects.filter(gcm=gcm_logado).exists() if gcm_logado else False
        context['form_midia'] = BoletimMidiaForm()

        return context

    def form_valid(self, form):
        if not form.instance.relatorgcm:
            form.instance.relatorgcm = getattr(self.request.user, 'gcm_profile', None)
        acao = self.request.POST.get('acao')

        if acao == 'finalizar':
            # Valida se o número do BI (CICON) foi preenchido antes de finalizar
            if not form.cleaned_data.get('numero_boletim'):
                form.add_error('numero_boletim', 'Informe o Nº do Boletim (CICON) antes de finalizar.')
                return self.form_invalid(form)

            form.instance.status = 'FINALIZADA'
            messages.success(self.request, 'Boletim finalizado com sucesso!')
            super().form_valid(form)
            return redirect('boletim_list')

        # Se clicou em "Salvar Rascunho"
        form.instance.status = 'EM_ANDAMENTO'
        messages.success(self.request, 'Boletim salvo com sucesso!')

        return super().form_valid(form)
    
    
class BoletimCancelarView(LoginRequiredMixin, View):
    # """Apaga o boletim APENAS se nunca foi salvo e não tem envolvidos/veículos.
    # Caso contrário, preserva o progresso e apenas volta para a lista."""
    def post(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)

        ja_foi_salvo = (boletim.updated_at - boletim.created_at).total_seconds() > 1
        tem_vinculos = boletim.envolvimentos.exists() or boletim.veiculos_associados.exists()

        if ja_foi_salvo or tem_vinculos:
            # Preserva o que o GCM já preencheu e apenas sai da tela
            messages.info(request, 'Edição cancelada pelo usuário.')
        else:
            # Nunca foi salvo e não tem nada vinculado: descarta do banco
            boletim.delete()
            messages.info(request, 'Boletim vazio foi descartado.')

        response = HttpResponse(status=204)
        response['HX-Redirect'] = reverse('boletim_list')
        return response


class BoletimGuarnicaoModalView(LoginRequiredMixin, View):
    """Carrega o conteúdo do modal e também responde à busca em tempo real."""
    def get(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        termo = request.GET.get('q', '').strip()

        # Busca GCMs ativos (ajuste o filtro se seu model Gcm tiver campo 'ativo')
        gcms = Gcm.objects.all().order_by('nome_guerra')

        if termo:
            gcms = gcms.filter(
                Q(nome_guerra__icontains=termo) |
                Q(nome__icontains=termo) |
                Q(matricula__icontains=termo)
            )

        # Limita a 20 resultados para ficar rápido no celular
        gcms = gcms[:20]
        ids_na_guarnicao = set(boletim.guarnicao.values_list('id', flat=True))

        context = {
            'boletim': boletim,
            'gcms': gcms,
            'ids_na_guarnicao': ids_na_guarnicao,
            'termo': termo,
        }

        # Se a requisição veio do input de busca dentro do modal, retorna só a tabela
                # Troque o if do HX-Target por este:
        if 'q' in request.GET:
            return render(request, 'partials/tabela_busca_guarnicao.html', context)

        # if request.headers.get('HX-Target') == 'tabela-resultados-guarnicao':
        #     return render(request, 'partials/tabela_busca_guarnicao.html', context)

        return render(request, 'partials/modal_guarnicao.html', context)


class BoletimGuarnicaoAdicionarView(LoginRequiredMixin, View):
    permission_required = 'boletim.change_boletim'
    """Adiciona o GCM ao boletim e atualiza tanto o botão no modal quanto a lista na tela principal."""
    def post(self, request, pk, gcm_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        gcm = get_object_or_404(Gcm, pk=gcm_id)

        boletim.guarnicao.add(gcm)

        context = {
            'boletim': boletim,
            'gcm': gcm,
            'ja_adicionado': True,
        }
        return render(request, 'partials/resposta_adicionar_guarnicao.html', context)


class BoletimGuarnicaoRemoverView(LoginRequiredMixin, View):
    """Remove o GCM do boletim e atualiza a lista e o contador na tela principal."""
    def post(self, request, pk, gcm_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        gcm = get_object_or_404(Gcm, pk=gcm_id)

        boletim.guarnicao.remove(gcm)

        return render(request, 'partials/lista_guarnicao.html', {'object': boletim})


class BoletimEnvolvidoModalView(LoginRequiredMixin, View):
    """Abre a busca de envolvidos no modal e filtra em tempo real."""
    def get(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        termo = request.GET.get('q', '').strip()

        envolvidos = Envolvido.objects.all().order_by('nome')

        if termo:
            termo_numerico = ''.join(filter(str.isdigit, termo))
            filtro = Q(nome__icontains=termo) | Q(identidade__icontains=termo)
            if termo_numerico:
                filtro |= Q(cpf__icontains=termo_numerico)
            envolvidos = envolvidos.filter(filtro)

        envolvidos = envolvidos[:15]
        ids_no_boletim = set(boletim.envolvimentos.values_list('envolvido_id', flat=True))

        context = {
            'boletim': boletim,
            'envolvidos': envolvidos,
            'ids_no_boletim': ids_no_boletim,
            'termo': termo,
        }

        if 'q' in request.GET:
            return render(request, 'partials/tabela_busca_envolvido.html', context)

        return render(request, 'partials/modal_envolvido.html', context)


class BoletimEnvolvidoFormView(LoginRequiredMixin, View):
    """Carrega o formulário (novo ou pessoa existente) e salva o vínculo no Boletim."""
    def get(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        envolvido_id = request.GET.get('envolvido_id')

        if envolvido_id:
            envolvido = get_object_or_404(Envolvido, pk=envolvido_id)
            form_envolvido = EnvolvidoForm(instance=envolvido)
            vinculo_existente = BoletimEnvolvimento.objects.filter(boletim=boletim, envolvido=envolvido).first()
            form_vinculo = BoletimEnvolvimentoForm(instance=vinculo_existente)
            # Conta quantos OUTROS boletins esse envolvido já possui (alerta de reincidência)

            # passagens_anteriores = BoletimEnvolvimento.objects.filter(envolvido=envolvido).exclude(boletim=boletim).select_related('boletim').order_by('-boletim__data_emissao')
            
            # Filtra apenas registros anteriores em que o envolvido figurou como AUTOR
            passagens_anteriores = (
                BoletimEnvolvimento.objects
                .filter(envolvido=envolvido, tipo_envolvimento='AUTOR')
                .exclude(boletim=boletim)
                .select_related('boletim')
                .order_by('-boletim__data_emissao')
            )
        else:
            envolvido = None
            # Já inicia com cidade/UF padrão para agilizar o cadastro
            form_envolvido = EnvolvidoForm(initial={
                'cidade': 'CONSELHEIRO LAFAIETE',
                'uf': 'MG',
            })
            form_vinculo = BoletimEnvolvimentoForm()
            passagens_anteriores = []
        

        gcm_logado = getattr(request.user, 'gcm_profile', None)
        termo_aceito = TermoAceiteMidia.objects.filter(gcm=gcm_logado).exists() if gcm_logado else False

        return render(request, 'partials/form_envolvido_modal.html', {
            'boletim': boletim,
            'envolvido': envolvido,
            'form_envolvido': form_envolvido,
            'form_vinculo': form_vinculo,
            'termo_aceito': termo_aceito,
            'form_foto': EnvolvidoFotoForm(),
            'passagens_anteriores': passagens_anteriores,
        })

    def post(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        envolvido_id = request.POST.get('envolvido_id')

        envolvido = get_object_or_404(Envolvido, pk=envolvido_id) if envolvido_id else None

        form_envolvido = EnvolvidoForm(request.POST, instance=envolvido)
        form_vinculo = BoletimEnvolvimentoForm(request.POST)

        if envolvido_id:          
            # Conta quantos OUTROS boletins esse envolvido já possui (alerta de reincidência)
            passagens_anteriores = BoletimEnvolvimento.objects.filter(envolvido=envolvido).exclude(boletim=boletim).select_related('boletim').order_by('-boletim__data_emissao')
        else:          
            passagens_anteriores = []

        if form_envolvido.is_valid() and form_vinculo.is_valid():
            with transaction.atomic():
                pessoa_salva = form_envolvido.save()
                    # se o GCM selecionar alguém que já estava no boletim para corrigir o tipo de envolvimento ou marcar "Conduzido à Delegacia", ele atualiza sem dar erro de duplicidade!).
                vinculo, criado = BoletimEnvolvimento.objects.update_or_create(
                    boletim=boletim,
                    envolvido=pessoa_salva,
                    defaults={
                        'tipo_envolvimento': form_vinculo.cleaned_data['tipo_envolvimento'],
                        'conduzido_delegacia': form_vinculo.cleaned_data['conduzido_delegacia'],
                        'resistencia_abordagem': form_vinculo.cleaned_data['resistencia_abordagem'],
                        'uso_algemas': form_vinculo.cleaned_data['uso_algemas'],
                    }
                )

            # Volta para a tela inicial de busca dentro do modal aberto + atualiza a lista na tela principal
            envolvidos = Envolvido.objects.all().order_by('nome')[:15]
            ids_no_boletim = set(boletim.envolvimentos.values_list('envolvido_id', flat=True))

            return render(request, 'partials/resposta_salvar_envolvido.html', {
                'boletim': boletim,
                'pessoa_salva': pessoa_salva,
                'envolvidos': envolvidos,
                'ids_no_boletim': ids_no_boletim,
                'termo': '',
            })

        # Se houver erro de validação (ex: CPF inválido), devolve o formulário com os erros
        gcm_logado = getattr(request.user, 'gcm_profile', None)
        termo_aceito = TermoAceiteMidia.objects.filter(gcm=gcm_logado).exists() if gcm_logado else False
        return render(request, 'partials/form_envolvido_modal.html', {
            'boletim': boletim,
            'envolvido': envolvido,
            'form_envolvido': form_envolvido,
            'form_vinculo': form_vinculo,
            'termo_aceito': termo_aceito,
            'form_foto': EnvolvidoFotoForm(),
            'passagens_anteriores': passagens_anteriores,
        })


class BoletimEnvolvidoRemoverView(LoginRequiredMixin, View):
    """Remove o vínculo do envolvido neste boletim e atualiza a seção na tela principal."""
    def post(self, request, pk, envolvimento_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        vinculo = get_object_or_404(BoletimEnvolvimento, pk=envolvimento_id, boletim=boletim)
        vinculo.delete()

        return render(request, 'partials/lista_envolvidos.html', {'object': boletim})

class BoletimVeiculoModalView(LoginRequiredMixin, View):
    """Abre a busca de veículos no modal e filtra por placa, modelo ou chassi em tempo real."""
    def get(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        termo = request.GET.get('q', '').strip()

        veiculos = Veiculo.objects.all().order_by('-id')

        if termo:
            termo_limpo = termo.replace('-', '').replace(' ', '').upper()
            veiculos = veiculos.filter(
                Q(placa__icontains=termo_limpo) |
                Q(marca_modelo__icontains=termo) |
                Q(chassi__icontains=termo_limpo)
            )

        veiculos = veiculos[:15]
        ids_no_boletim = set(boletim.veiculos_associados.values_list('veiculo_id', flat=True))

        context = {
            'boletim': boletim,
            'veiculos': veiculos,
            'ids_no_boletim': ids_no_boletim,
            'termo': termo,
        }

        if 'q' in request.GET:
            return render(request, 'partials/tabela_busca_veiculo.html', context)

        return render(request, 'partials/modal_veiculo.html', context)


class BoletimVeiculoFormView(LoginRequiredMixin, View):
    """Carrega o formulário (novo veículo ou existente) e salva o vínculo no Boletim."""
    def get(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        veiculo_id = request.GET.get('veiculo_id')

        if veiculo_id:
            veiculo = get_object_or_404(Veiculo, pk=veiculo_id)
            form_veiculo = VeiculoForm(instance=veiculo)
            vinculo_existente = BoletimVeiculo.objects.filter(boletim=boletim, veiculo=veiculo).first()
            form_vinculo = BoletimVeiculoForm(instance=vinculo_existente)
        else:
            veiculo = None
            form_veiculo = VeiculoForm(initial={'uf': 'MG'})
            form_vinculo = BoletimVeiculoForm()

        return render(request, 'partials/form_veiculo_modal.html', {
            'boletim': boletim,
            'veiculo': veiculo,
            'form_veiculo': form_veiculo,
            'form_vinculo': form_vinculo,
        })

    def post(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        veiculo_id = request.POST.get('veiculo_id')

        veiculo = get_object_or_404(Veiculo, pk=veiculo_id) if veiculo_id else None

        form_veiculo = VeiculoForm(request.POST, instance=veiculo)
        form_vinculo = BoletimVeiculoForm(request.POST)

        if form_veiculo.is_valid() and form_vinculo.is_valid():
            with transaction.atomic():
                veiculo_salvo = form_veiculo.save()

                BoletimVeiculo.objects.update_or_create(
                    boletim=boletim,
                    veiculo=veiculo_salvo,
                    defaults={
                        'procedimento_adotado': form_vinculo.cleaned_data['procedimento_adotado'],
                         'situacao_veiculo': form_vinculo.cleaned_data['situacao_veiculo'],
                        'avarias': form_vinculo.cleaned_data['avarias'],
                        'observacoes': form_vinculo.cleaned_data['observacoes'],
                    }
                )

            # Volta para a tela inicial de busca dentro do modal aberto + atualiza a lista na tela principal
            veiculos = Veiculo.objects.all().order_by('-id')[:15]
            ids_no_boletim = set(boletim.veiculos_associados.values_list('veiculo_id', flat=True))

            return render(request, 'partials/resposta_salvar_veiculo.html', {
                'boletim': boletim,
                'veiculo_salvo': veiculo_salvo,
                'veiculos': veiculos,
                'ids_no_boletim': ids_no_boletim,
                'termo': '',
            })

        return render(request, 'partials/form_veiculo_modal.html', {
            'boletim': boletim,
            'veiculo': veiculo,
            'form_veiculo': form_veiculo,
            'form_vinculo': form_vinculo,
        })

class BoletimVeiculoRemoverView(LoginRequiredMixin, View):
    """Remove o vínculo do veículo neste boletim e atualiza a seção na tela principal."""
    def post(self, request, pk, veiculo_associado_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        vinculo = get_object_or_404(BoletimVeiculo, pk=veiculo_associado_id, boletim=boletim)
        vinculo.delete()

        return render(request, 'partials/lista_veiculos.html', {'object': boletim})

# class BulletinPDFView(LoginRequiredMixin, PermissionRequiredMixin, View):
#     permission_required = 'boletim.view_boletim'

#     def get(self, request, pk):
#         #envolvimentos e veiculos_acossicaods sao os related_names nas tabelas
#         #BoletimEnvolvimento e BoletimVeiculos
#         queryset = Boletim.objects.prefetch_related(
#             'envolvimentos__envolvido',
#             'veiculos_associados__veiculo',
#             'guarnicao',
#             'relatorgcm',
#             'coordenar_turno',
#         )
        
#         bulletin = get_object_or_404(queryset, pk=pk)

#         envolvimentos = bulletin.envolvimentos.all()
#         veiculos = bulletin.veiculos_associados.all()
#         relatorgcm = bulletin.relatorgcm
#         coordenar_turno = bulletin.coordenar_turno
#         linhas_historico = bulletin.historico.splitlines() if bulletin.historico else []
#         template_path = 'bulletin_pdf.html'
#         #caminhologolocal = caminho fisico da pasta static no servidor local pra usar no pdf usando xhtml2pdf
#         caminhologolocal = finders.find('images/brasao.png')
#         # envolvimentos = bulletin.boletimenvolvimento_set.all()
#         # print(bulletin.historico)
        
#         total_envolvimentos = envolvimentos.count()
#         array_envolvidosvazios = []
#         if total_envolvimentos < 5:
#             for i in range(total_envolvimentos + 1, 6):
#                 array_envolvidosvazios.append(i)

#         conteudo_historico = bulletin.historico
#         if conteudo_historico:
#             # Conta o número de linhas
#             total_linhas_historico = conteudo_historico.count('\n') + 1            
#         else:
#             total_linhas_historico = 0
#         linhas_para_loop = range(1,  56-total_linhas_historico)

	           
#         context = {
#             'bulletin': bulletin,
#             'envolvimentos': envolvimentos,
#             'veiculos': veiculos,
#             'relatorgcm': relatorgcm,
#             'coordenar_turno': coordenar_turno,
#             'array_envolvidosvazios': array_envolvidosvazios,
#             'caminho_local_logo': caminhologolocal,
#             'linhas_para_loop': linhas_para_loop,
#             'linhas_historico': linhas_historico,
#         }

#         template = get_template(template_path)
#         html = template.render(context)

#         # Cria um buffer de memória
#         response = HttpResponse(content_type='application/pdf')
#         response['Content-Disposition'] = 'inline; filename="boletim.pdf"'

#         result = BytesIO()
#         pdf = pisa.pisaDocument(BytesIO(html.encode('utf-8')), result)

#         if not pdf.err:
#             response.write(result.getvalue())
#             return response
#         else:
#             return HttpResponse('Erro ao gerar PDF', status=500)

class BulletinPDFView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = 'boletim.view_boletim'

    def get_queryset(self):
        user = self.request.user
        queryset = Boletim.objects.prefetch_related(
            'envolvimentos__envolvido',
            'veiculos_associados__veiculo',
            'guarnicao',
        ).select_related(
            'relatorgcm',
            'coordenar_turno',
        )

        # Superusuários ou usuários com permissão de supervisão/comando veem todos
        if user.is_superuser or user.has_perm('boletim.ver_todos_boletins'):
            return queryset

        # Verifica se o usuário logado possui perfil GCM vinculado
        gcm_logado = getattr(user, 'gcm_profile', None)
        if not gcm_logado:
            return queryset.none()

        # Permite apenas boletins em que o GCM logado é o Relator
        return queryset.filter(relatorgcm=gcm_logado)

    def get(self, request, pk):
        bulletin = get_object_or_404(self.get_queryset(), pk=pk)

        envolvimentos = bulletin.envolvimentos.all()
        veiculos = bulletin.veiculos_associados.all()
        relatorgcm = bulletin.relatorgcm
        coordenar_turno = bulletin.coordenar_turno
        linhas_historico = bulletin.historico.splitlines() if bulletin.historico else []
        template_path = 'bulletin_pdf.html'
        caminhologolocal = finders.find('images/brasao.png')

        total_envolvimentos = envolvimentos.count()
        array_envolvidosvazios = []
        if total_envolvimentos < 5:
            for i in range(total_envolvimentos + 1, 6):
                array_envolvidosvazios.append(i)

        conteudo_historico = bulletin.historico
        if conteudo_historico:
            total_linhas_historico = conteudo_historico.count('\n') + 1
        else:
            total_linhas_historico = 0
        linhas_para_loop = range(1, 56 - total_linhas_historico)

        context = {
            'bulletin': bulletin,
            'envolvimentos': envolvimentos,
            'veiculos': veiculos,
            'relatorgcm': relatorgcm,
            'coordenar_turno': coordenar_turno,
            'array_envolvidosvazios': array_envolvidosvazios,
            'caminho_local_logo': caminhologolocal,
            'linhas_para_loop': linhas_para_loop,
            'linhas_historico': linhas_historico,
        }

        template = get_template(template_path)
        html = template.render(context)

        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'inline; filename="boletim.pdf"'

        result = BytesIO()
        pdf = pisa.pisaDocument(BytesIO(html.encode('utf-8')), result)

        if not pdf.err:
            response.write(result.getvalue())
            return response
        else:
            return HttpResponse('Erro ao gerar PDF', status=500)

# class BuscarCepHTMXView(LoginRequiredMixin, View):
#     """Consulta o ViaCEP via curl do sistema e retorna o bloco de endereço para o HTMX."""
#     def get(self, request, *args, **kwargs):
#         cep_bruto = request.GET.get('cep', '')
#         cep = ''.join(filter(str.isdigit, cep_bruto))

#         if len(cep) != 8:
#             return HttpResponse(status=204)

#         endereco = ''
#         bairro = ''
#         cidade = 'CONSELHEIRO LAFAIETE'
#         uf = 'MG'

#         try:
#             url = f'https://viacep.com.br/ws/{cep}/json/'
#             resultado = subprocess.check_output(
#                 ['curl', '-s', '--max-time', '5', url],
#                 text=True
#             )
#             dados = json.loads(resultado)

#             if not dados.get('erro'):
#                 endereco = (dados.get('logradouro') or '').upper()
#                 bairro = (dados.get('bairro') or '').upper()
#                 cidade = (dados.get('localidade') or 'CONSELHEIRO LAFAIETE').upper()
#                 uf = (dados.get('uf') or 'MG').upper()
#         except Exception as erro:
#             print(f'Erro ao consultar ViaCEP ({cep}): {erro}')
#             return HttpResponse(status=204)

#         form_envolvido = EnvolvidoForm(initial={
#             'endereco': endereco,
#             'bairro': bairro,
#             'cidade': cidade,
#             'uf': uf,
#         })

#         return render(request, 'partials/campos_endereco_oob.html', {
#             'form_envolvido': form_envolvido,
#         })
class BuscarCepHTMXView(LoginRequiredMixin, View):
    """Consulta o ViaCEP (Python nativo em produção + fallback curl no WSL) e atualiza o endereço."""
    def get(self, request, *args, **kwargs):
        cep_bruto = request.GET.get('cep', '')
        cep = ''.join(filter(str.isdigit, cep_bruto))

        if len(cep) != 8:
            return HttpResponse(status=204)

        url = f'https://viacep.com.br/ws/{cep}/json/'
        dados = None

        # 1. Tenta via urllib nativo do Python (funciona direto em produção no EasyPanel/Docker)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'GCM-Digital/1.0'})
            contexto_ssl = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=5, context=contexto_ssl) as response:
                dados = json.loads(response.read().decode('utf-8'))
        except Exception:
            # 2. Fallback para curl (caso esteja rodando localmente no WSL com bug de DNS no Python)
            try:
                resultado = subprocess.check_output(
                    ['curl', '-s', '--max-time', '5', url],
                    text=True
                )
                dados = json.loads(resultado)
            except Exception as erro:
                print(f'Erro ao consultar ViaCEP ({cep}): {erro}')
                return HttpResponse(status=204)

        if not dados or dados.get('erro'):
            return HttpResponse(status=204)

        form_envolvido = EnvolvidoForm(initial={
            'endereco': (dados.get('logradouro') or '').upper(),
            'bairro': (dados.get('bairro') or '').upper(),
            'cidade': (dados.get('localidade') or 'CONSELHEIRO LAFAIETE').upper(),
            'uf': (dados.get('uf') or 'MG').upper(),
        })

        return render(request, 'partials/campos_endereco_oob.html', {
            'form_envolvido': form_envolvido,
        })


class EnvolvidoFotoModalView(LoginRequiredMixin, View):
    """Abre o modal exclusivo de fotos e termo de compromisso de um envolvido vinculado."""
    def get(self, request, pk, envolvido_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        envolvido = get_object_or_404(Envolvido, pk=envolvido_id)
        gcm_logado = getattr(request.user, 'gcm_profile', None)
        termo_aceito = TermoAceiteMidia.objects.filter(gcm=gcm_logado).exists() if gcm_logado else False

        return render(request, 'partials/modal_fotos_envolvido.html', {
            'boletim': boletim,
            'envolvido': envolvido,
            'termo_aceito': termo_aceito,
            'form_foto': EnvolvidoFotoForm(),
        })

class EnvolvidoFotoAdicionarView(LoginRequiredMixin, View):
    """Adiciona fotografia ao cadastro geral do Envolvido."""
    def post(self, request, pk, envolvido_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        envolvido = get_object_or_404(Envolvido, pk=envolvido_id)
        gcm_logado = getattr(request.user, 'gcm_profile', None)

        termo_aceito = TermoAceiteMidia.objects.filter(gcm=gcm_logado).exists() if gcm_logado else False
        if not termo_aceito:
            return render(request, 'partials/modal_fotos_envolvido.html', {
                'boletim': boletim,
                'envolvido': envolvido,
                'termo_aceito': False,
                'form_foto': EnvolvidoFotoForm(),
            })

        form_foto = EnvolvidoFotoForm(request.POST, request.FILES)
        if form_foto.is_valid():
            foto_obj = form_foto.save(commit=False)
            foto_obj.envolvido = envolvido
            foto_obj.boletim_origem = boletim
            foto_obj.enviado_por = gcm_logado
            foto_obj.save()
            form_foto = EnvolvidoFotoForm()

        return render(request, 'partials/modal_fotos_envolvido.html', {
            'boletim': boletim,
            'envolvido': envolvido,
            'termo_aceito': True,
            'form_foto': form_foto,
            'atualizar_lista': True,
        })

class EnvolvidoFotoRemoverView(LoginRequiredMixin, View):
    """Remove uma fotografia do cadastro do Envolvido."""
    def post(self, request, pk, envolvido_id, foto_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        envolvido = get_object_or_404(Envolvido, pk=envolvido_id)
        foto_obj = get_object_or_404(EnvolvidoFoto, pk=foto_id, envolvido=envolvido)
        if foto_obj.foto:
            foto_obj.foto.delete(save=False)
        foto_obj.delete()

        return render(request, 'partials/modal_fotos_envolvido.html', {
            'boletim': boletim,
            'envolvido': envolvido,
            'termo_aceito': True,
            'form_foto': EnvolvidoFotoForm(),
            'atualizar_lista': True,
        })


def obter_ip_cliente(request):
    """Captura o IP real do dispositivo do GCM para auditoria do Termo."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')

class AceitarTermoMidiaView(LoginRequiredMixin, View):
    """Registra a assinatura digital do Termo de Compromisso pelo GCM logado."""
    def post(self, request, *args, **kwargs):
        gcm_logado = getattr(request.user, 'gcm_profile', None)
        if not gcm_logado:
            return HttpResponse('Perfil GCM não encontrado.', status=403)

        if request.POST.get('concordo_termo') == 'on':
            TermoAceiteMidia.objects.get_or_create(
                gcm=gcm_logado,
                defaults={
                    'versao_termo': '1.0',
                    'ip_aceite': obter_ip_cliente(request),
                }
            )

        boletim_id = request.POST.get('boletim_id')
        envolvido_id = request.POST.get('envolvido_id')

        # 1. Se assinou de dentro do Modal de Fotos de um Envolvido
        if boletim_id and envolvido_id:
            boletim = get_object_or_404(Boletim, pk=boletim_id)
            envolvido = get_object_or_404(Envolvido, pk=envolvido_id)
            return render(request, 'partials/modal_fotos_envolvido.html', {
                'boletim': boletim,
                'envolvido': envolvido,
                'termo_aceito': True,
                'form_foto': EnvolvidoFotoForm(),
            })

        # 2. Se assinou pela Seção 8 do Boletim
        if boletim_id:
            boletim = get_object_or_404(Boletim, pk=boletim_id)
            return render(request, 'partials/secao_midias_boletim.html', {
                'object': boletim,
                'termo_aceito': True,
                'form_midia': BoletimMidiaForm(),
            })

        return HttpResponse(status=204)

class BoletimMidiaAdicionarView(LoginRequiredMixin, View):
    """Faz o upload de foto ou vídeo curto (até 30MB) na ocorrência."""
    def post(self, request, pk, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        gcm_logado = getattr(request.user, 'gcm_profile', None)

        termo_aceito = TermoAceiteMidia.objects.filter(gcm=gcm_logado).exists() if gcm_logado else False
        if not termo_aceito:
            return render(request, 'partials/secao_midias_boletim.html', {
                'object': boletim,
                'termo_aceito': False,
                'form_midia': BoletimMidiaForm(),
            })

        form_midia = BoletimMidiaForm(request.POST, request.FILES)
        if form_midia.is_valid():
            midia = form_midia.save(commit=False)
            midia.boletim = boletim
            midia.enviado_por = gcm_logado
            midia.save()
            form_midia = BoletimMidiaForm()

        return render(request, 'partials/secao_midias_boletim.html', {
            'object': boletim,
            'termo_aceito': True,
            'form_midia': form_midia,
        })


class BoletimMidiaRemoverView(LoginRequiredMixin, View):
    """Remove uma mídia anexada ao boletim (apagando também o arquivo físico)."""
    def post(self, request, pk, midia_id, *args, **kwargs):
        boletim = get_object_or_404(Boletim, pk=pk)
        midia = get_object_or_404(BoletimMidia, pk=midia_id, boletim=boletim)
        if midia.arquivo:
            midia.arquivo.delete(save=False)
        midia.delete()

        return render(request, 'partials/secao_midias_boletim.html', {
            'object': boletim,
            'termo_aceito': True,
            'form_midia': BoletimMidiaForm(),
        })

class ReconhecimentoSuspeitosView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Galeria de consulta visual de indivíduos com fotografia e registros como AUTOR."""
    permission_required = 'boletim.view_boletim'

    def dispatch(self, request, *args, **kwargs):
        # Verifica se o usuário logado possui um perfil GCM cadastrado
        gcm_logado = getattr(request.user, 'gcm_profile', None)
        if not gcm_logado:
            messages.error(
                request,
                'Você precisa concluir seu cadastro funcional de GCM !'
            )
            return redirect('gcm_list')

        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        # Garante que apenas GCMs ativos ou superusuários acessem
        if not (request.user.is_superuser or getattr(request.user, 'gcm_profile', None)):
            return HttpResponse('Acesso restrito ao efetivo da GCM.', status=403)

        q = request.GET.get('q', '').strip()
        bairro = request.GET.get('bairro', '').strip()
        ordem = request.GET.get('ordem', 'recentes')

        # Filtra apenas envolvidos que possuem foto E já foram qualificados como AUTOR
        queryset = (
            Envolvido.objects
            .filter(fotos__isnull=False, participacoes__tipo_envolvimento='AUTOR')
            .annotate(
                total_autor=Count(
                    'participacoes',
                    filter=Q(participacoes__tipo_envolvimento='AUTOR'),
                    distinct=True
                ),
                total_fotos=Count('fotos', distinct=True)
            )
            .prefetch_related('fotos', 'participacoes__boletim')
            .distinct()
        )

        if q:
            queryset = queryset.filter(
                Q(nome__icontains=q) |
                Q(cpf__icontains=q) |
                Q(mae__icontains=q) |
                Q(fotos__observacao__icontains=q) |
                Q(participacoes__boletim__tipificacao_ocorrencia__icontains=q)
            ).distinct()

        if bairro:
            queryset = queryset.filter(
                Q(bairro__icontains=bairro) |
                Q(participacoes__boletim__bairro_dofato__icontains=bairro)
            ).distinct()

        if ordem == 'reincidencia':
            queryset = queryset.order_by('-total_autor', 'nome')
        else:
            queryset = queryset.order_by('-fotos__created_at', 'nome')

        paginator = Paginator(queryset, 12)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        context = {
            'suspeitos': page_obj,
            'page_obj': page_obj,
            'q': q,
            'bairro': bairro,
            'ordem': ordem,
        }

        if request.headers.get('HX-Request'):
            return render(request, 'partials/lista_reconhecimento.html', context)

        return render(request, 'reconhecimento_suspeitos.html', context)


class ReconhecimentoDetalheModalView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Abre modal com todas as fotos (rosto, perfil, tatuagens) e histórico de ocorrências do indivíduo."""
    permission_required = 'boletim.view_boletim'

    def get(self, request, envolvido_id, *args, **kwargs):
        envolvido = get_object_or_404(
            Envolvido.objects.prefetch_related('fotos', 'participacoes__boletim'),
            pk=envolvido_id
        )
        passagens_autor = envolvido.participacoes.filter(tipo_envolvimento='AUTOR').select_related('boletim').order_by('-boletim__data_emissao')

        return render(request, 'partials/modal_detalhe_reconhecimento.html', {
            'envolvido': envolvido,
            'passagens_autor': passagens_autor,
            'gcm_logado': getattr(request.user, 'gcm_profile', None),
            'pode_ver_todos': request.user.is_superuser or request.user.groups.filter(name__iexact='comando').exists(),
        })


class ConsultaVeiculoView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Consulta rápida de veículos por Placa, Chassi ou Nº do Motor com histórico de passagens."""
    permission_required = 'boletim.view_boletim'

    def dispatch(self, request, *args, **kwargs):
            # Verifica se o usuário logado possui um perfil GCM cadastrado
            gcm_logado = getattr(request.user, 'gcm_profile', None)
            if not gcm_logado:
                messages.error(
                    request,
                    'Você precisa concluir seu cadastro funcional de GCM.'
                )
                return redirect('gcm_list')

            return super().dispatch(request, *args, **kwargs)
    
    def get(self, request, *args, **kwargs):
        if not (request.user.is_superuser or getattr(request.user, 'gcm_profile', None)):
            return HttpResponse('Acesso restrito ao efetivo da GCM.', status=403)

        q_raw = request.GET.get('q', '').strip().upper()
        q_limpo = q_raw.replace('-', '').replace(' ', '')

        queryset = Veiculo.objects.prefetch_related(
            'historico_boletins__boletim__relatorgcm'
        ).distinct()

        if len(q_limpo) >= 3:
            veiculos = queryset.filter(
                Q(placa__icontains=q_limpo) |
                Q(placa__icontains=q_raw) |
                Q(chassi__icontains=q_limpo) |
                Q(numero_motor__icontains=q_limpo)
            ).order_by('placa')[:15]
        else:
            veiculos = queryset.order_by('-id')[:10]

        context = {
            'veiculos': veiculos,
            'q': q_raw,
            'gcm_logado': getattr(request.user, 'gcm_profile', None),
            'pode_ver_todos': request.user.is_superuser or request.user.has_perm('boletim.ver_todos_boletins'),
        }

        if request.headers.get('HX-Request'):
            return render(request, 'partials/lista_consulta_veiculos.html', context)

        return render(request, 'partials/consulta_veiculos.html', context)



from django.http import JsonResponse
import ssl

class BuscarEnderecoGpsView(LoginRequiredMixin, View):
    """Converte latitude e longitude em endereço via servidor."""
    def get(self, request, *args, **kwargs):
        lat = request.GET.get('lat', '').strip()
        lon = request.GET.get('lon', '').strip()

        if not lat or not lon:
            return JsonResponse({'erro': 'Coordenadas não informadas.'}, status=400)

        contexto_ssl = ssl._create_unverified_context()
        resultado = {
            'rua': '',
            'numero': '',
            'bairro': '',
            'cidade': 'CONSELHEIRO LAFAIETE',
            'uf': 'MG',
        }
        # 1. Consulta OpenStreetMap Nominatim (caminho completo /reverse)
        try:
            host_nom = 'nominatim.' + 'openstreetmap.org'
            caminho_nom = '/reverse'
            url_nom = f'https://{host_nom}{caminho_nom}?format=jsonv2&lat={lat}&lon={lon}&accept-language=pt-BR'


            req_nom = urllib.request.Request(
                url_nom,
                headers={'User-Agent': 'GCM-Digital-Conselheiro-Lafaiete/1.0'}
            )
            with urllib.request.urlopen(req_nom, timeout=6, context=contexto_ssl) as resp:
                dados_nom = json.loads(resp.read().decode('utf-8'))
                addr = dados_nom.get('address', {})
                resultado['rua'] = (addr.get('road') or addr.get('pedestrian') or addr.get('street') or '').upper()
                resultado['numero'] = (addr.get('house_number') or '').upper()
                resultado['bairro'] = (addr.get('suburb') or addr.get('neighbourhood') or addr.get('quarter') or '').upper()
                resultado['cidade'] = (addr.get('city') or addr.get('town') or addr.get('municipality') or 'CONSELHEIRO LAFAIETE').upper()
                iso_uf = addr.get('ISO3166-2-lvl4', '')
                if iso_uf:
                    resultado['uf'] = iso_uf.replace('BR-', '').upper()
        except Exception:
            pass

        # 2. Fallback BigDataCloud (caminho completo /data/reverse-geocode-client)
        if not resultado['rua'] and not resultado['bairro']:
            try:
                host_bdc = 'api.' + 'bigdatacloud.net'
                caminho_bdc = '/data/reverse-geocode-client'
                url_bdc = f'https://{host_bdc}{caminho_bdc}?latitude={lat}&longitude={lon}&localityLanguage=pt'

                req_bdc = urllib.request.Request(url_bdc, headers={'User-Agent': 'GCM-Digital/1.0'})
                with urllib.request.urlopen(req_bdc, timeout=6, context=contexto_ssl) as resp:
                    dados_bdc = json.loads(resp.read().decode('utf-8'))
                    resultado['bairro'] = (dados_bdc.get('locality') or '').upper()
                    resultado['cidade'] = (dados_bdc.get('city') or 'CONSELHEIRO LAFAIETE').upper()
                    sub = dados_bdc.get('principalSubdivisionCode', '')
                    if sub:
                        resultado['uf'] = sub.replace('BR-', '').upper()
            except Exception as e:
                return JsonResponse({'erro': f'Falha na consulta externa: {e}'}, status=502)

        return JsonResponse(resultado)
