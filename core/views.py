from django.shortcuts import render
from datetime import date, timedelta
from django.db.models import Q
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from boletim.models import Boletim
from django.db.models import Count

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        gcm_logado = getattr(user, 'gcm_profile', None)
        trinta_dias_atras = date.today() - timedelta(days=30)

        if gcm_logado:
            meus_boletins = Boletim.objects.filter(relatorgcm=gcm_logado)
        elif user.is_superuser or user.has_perm('boletim.ver_todos_boletins'):
            meus_boletins = Boletim.objects.all()
        else:
            meus_boletins = Boletim.objects.none()

        context['gcm_logado'] = gcm_logado
        context['total_rascunhos'] = meus_boletins.filter(status='EM_ANDAMENTO').count()

        # Finalizados pelo agente nos últimos 30 dias
        context['total_finalizados_mes'] = meus_boletins.filter(
            status='FINALIZADA',
            data_emissao__gte=trinta_dias_atras,
        ).count()

        context['total_geral_relator'] = meus_boletins.exclude(status='CANCELADA').count()

        # Total geral da corporação nos últimos 30 dias
        context['total_corporacao_mes'] = Boletim.objects.filter(
            status='FINALIZADA',
            data_emissao__gte=trinta_dias_atras,
        ).count()

        context['boletins_em_andamento'] = (
            meus_boletins
            .filter(status='EM_ANDAMENTO')
            .order_by('-updated_at', '-id')[:6]
        )

        context['ultimos_finalizados'] = (
            meus_boletins
            .filter(status='FINALIZADA')
            .order_by('-data_emissao', '-id')[:5]
        )

        # Top 5 Naturezas / Tipificações mais atendidas pela corporação nos últimos 30 dias
        base_30_dias = Boletim.objects.filter(
            status='FINALIZADA',
            data_emissao__gte=trinta_dias_atras,
        ).exclude(descricao_natureza='').exclude(descricao_natureza__isnull=True)

        total_com_natureza = base_30_dias.count() or 1  # Evita divisão por zero

        ranking_naturezas = (
            base_30_dias
            .values('descricao_natureza')
            .annotate(total=Count('id'))
            .order_by('-total')[:5]
        )

        # Calcula o percentual de cada natureza para a barra de progresso
        lista_naturezas = []
        for item in ranking_naturezas:
            percentual = round((item['total'] / total_com_natureza) * 100)
            lista_naturezas.append({
                'natureza': item['descricao_natureza'],
                'total': item['total'],
                'percentual': percentual,
            })

        context['naturezas_mais_atendidas'] = lista_naturezas

        return context
   
# def home(request):
#     return render(request, 'home.html')

# def teste(request):
#     return render(request, 'teste.html')
