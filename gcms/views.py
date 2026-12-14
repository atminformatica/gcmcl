from django.urls import reverse_lazy
from django.shortcuts import redirect
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView
from . import models, forms
from .models import Gcm
from django.http import HttpResponse
from django.contrib.auth.models import User 
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin

import json
import ssl
import subprocess
import urllib.request
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View
from django.contrib import messages
from django.conf import settings
from django.contrib.auth.models import Group
from django.views import View


def usuario_e_comando_ou_admin(user):
    """Retorna True se o usuário for superusuário ou pertencer ao grupo Comando."""
    return (
        user.is_superuser
        or user.groups.filter(name__iexact='comando').exists()
        # or user.has_perm('boletim.ver_todos_boletins')
        # grupo comando ja tem permissao ver_todos_boletins
    )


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

        form_envolvido = forms.GcmForm(initial={
            'endereco': (dados.get('logradouro') or '').upper(),
            'bairro': (dados.get('bairro') or '').upper(),
            'cidade': (dados.get('localidade') or 'CONSELHEIRO LAFAIETE').upper(),
            'uf': (dados.get('uf') or 'MG').upper(),
        })

        return render(request, 'partials/campos_endereco_oob.html', {
            'form_envolvido': form_envolvido,
        })

class GcmListView(LoginRequiredMixin, ListView):
    model = models.Gcm
    template_name = 'gcm_list.html'
    context_object_name = 'gcms'
    paginate_by = 10
    permission_required = 'gcms.view_gcm'

    def get_queryset(self):    
        user = self.request.user
        queryset = super().get_queryset()
        pesquisar_nome = self.request.GET.get('pesquisar_nome')
        pesquisar_cpf = self.request.GET.get('pesquisar_cpf')
        pesquisar_identidade = self.request.GET.get('pesquisar_identidade')
        pesquisar_matricula = self.request.GET.get('pesquisar_matricula')

        if not usuario_e_comando_ou_admin(user):
            queryset = queryset.filter(user=user)

        if pesquisar_nome:
            queryset = queryset.filter(nome__icontains=pesquisar_nome)                   
            
        if pesquisar_cpf:
            queryset = queryset.filter(cpf__icontains=pesquisar_cpf)                   
            
        if pesquisar_identidade:
            queryset = queryset.filter(identidade__icontains=pesquisar_identidade)                   
            
        if pesquisar_matricula:
            queryset = queryset.filter(matricula__icontains=pesquisar_matricula)                   
            
        return queryset
    
    #esse metodo permite adicionar mais dados ao contexto da view
    #que sera enviado para a  template html
    #vamos adicionar as categorias e marcas
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['usuarios'] = User.objects.all()

        user = self.request.user
        e_comando = usuario_e_comando_ou_admin(user)
        tem_cadastro_gcm = hasattr(user, 'gcm_profile') and user.gcm_profile is not None

        context['pode_gerenciar_todos'] = e_comando
        context['precisa_codigo_acesso'] = not e_comando and not tem_cadastro_gcm
        
        return context

class GcmCreateView(LoginRequiredMixin, CreateView):
    model = models.Gcm
    template_name = 'gcm_create.html'
    form_class = forms.GcmForm
    success_url = reverse_lazy('gcm_list')
    permission_required = 'gcms.add_gcm'

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        e_comando = usuario_e_comando_ou_admin(user)
        tem_cadastro_gcm = hasattr(user, 'gcm_profile') and user.gcm_profile is not None

        if not e_comando:
            if tem_cadastro_gcm:
                messages.info(request, 'Você já possui uma ficha cadastrada. Edite seus dados abaixo.')
                return redirect('gcm_update', pk=user.gcm_profile.pk)

            e_grupo_gcm = user.groups.filter(name__iexact='GCM').exists()
            codigo_validado = request.session.get('codigo_gcm_validado', False)

            if not (e_grupo_gcm or codigo_validado):
                messages.error(request, 'Informe o código de acesso da corporação antes de iniciar seu cadastro.')
                return redirect('gcm_list')

        return super().dispatch(request, *args, **kwargs)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Se não for Comando/Admin, trava o campo 'user' no próprio usuário logado
        if not usuario_e_comando_ou_admin(self.request.user) and 'user' in form.fields:
            form.fields['user'].initial = self.request.user
            form.fields['user'].disabled = True
        return form

    def form_valid(self, form):
        if not usuario_e_comando_ou_admin(self.request.user):
            form.instance.user = self.request.user
        messages.success(self.request, 'Cadastro de GCM realizado com sucesso!')
        return super().form_valid(form)

class GcmDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = models.Gcm
    template_name = 'gcm_detail.html'  # Ajuste conforme a pasta dos seus templates
    context_object_name = 'object'         # Padrão do Django (funciona direto com o HTML anterior)
    permission_required = 'gcms.view_gcm'

    def get_queryset(self):
        user = self.request.user
        if usuario_e_comando_ou_admin(user):
            return Gcm.objects.all()
        return Gcm.objects.filter(user=user)

class GcmDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = models.Gcm
    permission_required = 'gcms.delete_gcm'
    success_url = reverse_lazy('gcm_list')

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        # Se for HTMX, retorna vazio para remover a linha da tabela
        if request.headers.get('HX-Request'):
            return HttpResponse("")
        # Se for formulário tradicional (tela de detalhes), redireciona normalmente
        return super().delete(request, *args, **kwargs)
    
    def dispatch(self, request, *args, **kwargs):
        if not usuario_e_comando_ou_admin(request.user):
            return HttpResponse('Apenas o Comando ou Superusuário pode excluir cadastros de GCM.', status=403)
        return super().dispatch(request, *args, **kwargs)

class GcmUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = models.Gcm
    template_name = 'gcm_update.html' 
    form_class = forms.GcmForm
    success_url = reverse_lazy('gcm_list')
    permission_required = 'gcms.change_gcm'

    def get_queryset(self):
        user = self.request.user
        if usuario_e_comando_ou_admin(user):
            return Gcm.objects.all()
        return Gcm.objects.filter(user=user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Guarda comum não pode trocar o vínculo de usuário do próprio cadastro
        if not usuario_e_comando_ou_admin(self.request.user) and 'user' in form.fields:
            form.fields['user'].disabled = True
        return form

    def form_valid(self, form):
        messages.success(self.request, 'Dados cadastrais atualizados com sucesso!')
        return super().form_valid(form)


class ValidarCodigoAcessoGcmView(LoginRequiredMixin, View):
    """Valida o código de acesso da corporação e libera o auto-cadastro do GCM."""
    def post(self, request, *args, **kwargs):
        codigo_digitado = request.POST.get('codigo_acesso', '').strip()
        codigo_correto = getattr(settings, 'GCM_CODIGO_ACESSO', '')

        if not codigo_correto or codigo_digitado != codigo_correto:
            messages.error(request, 'Código de acesso inválido. Solicite o código atualizado ao Comando.')
            return redirect('gcm_list')

        # Código válido: inclui o usuário no grupo GCM e libera a sessão
        grupo_gcm, _ = Group.objects.get_or_create(name='gcm')
        request.user.groups.add(grupo_gcm)
        request.session['codigo_gcm_validado'] = True

        messages.success(request, 'Código validado! Preencha seus dados cadastrais abaixo.')
        return redirect('gcm_create')
