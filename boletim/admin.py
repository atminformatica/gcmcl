from django.contrib import admin
# (Caso você também precise importar o EnvolvidoForm no admin.py no futuro, 
# importe-o pelo nome específico: from .forms import EnvolvidoForm 
# para não sobrescrever o forms do Django).
from django import forms
from django.db import models

from django.utils.html import format_html
from .models import (
    Boletim, Envolvido, BoletimEnvolvimento, Veiculo, BoletimVeiculo,
    TermoAceiteMidia, BoletimMidia, EnvolvidoFoto
)

@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    # Deixa todos os inputs de texto visualmente em MAIÚSCULO no Admin
    formfield_overrides = {
        models.CharField: {
            'widget': forms.TextInput(attrs={'style': 'text-transform: uppercase;'})
        },
        models.TextField: {
            'widget': forms.Textarea(attrs={'style': 'text-transform: uppercase;'})
        },
    }

    # Colunas exibidas na listagem principal
    list_display = ('placa', 'uf', 'categoria', 'marca_modelo', 'cor', 'chassi', 'situacao_veiculo')

    # Campos clicáveis que abrem o registro
    list_display_links = ('placa', 'marca_modelo')

    # Barra de pesquisa
    search_fields = ('placa', 'chassi', 'numero_motor', 'marca_modelo')

    # Filtros na barra lateral direita
    list_filter = ('categoria', 'uf', 'cor')

    # Campos apenas de leitura
    readonly_fields = ('created_at', 'updated_at')

    # Organização dos campos em seções no formulário de edição
    fieldsets = (
        ('Identificação do Veículo', {
            'fields': (
                ('categoria', 'marca_modelo', 'cor'),
                ('placa', 'uf'),
                ('ano_fabricacao', 'ano_modelo'),
            )
        }),
        ('Numeração e Chassi', {
            'fields': (
                ('chassi', 'numero_motor'),
            )
        }),
        ('Estado e Observações', {
            'fields': (
                'situacao_veiculo',
                'avarias',
                'observacoes',
            )
        }),
        ('Registros do Sistema', {
            'classes': ('collapse',),
            'fields': (('created_at', 'updated_at'),)
        }),
    )


# 1. Inline de Fotos e Vídeos dentro do BoletimAdmin
class BoletimMidiaInline(admin.TabularInline):
    model = BoletimMidia
    extra = 1
    fields = ('preview_midia', 'arquivo', 'tipo', 'descricao', 'enviado_por', 'created_at')
    readonly_fields = ('preview_midia', 'tipo', 'created_at')

    @admin.display(description='Prévia')
    def preview_midia(self, obj):
        if not obj.pk or not obj.arquivo:
            return "—"
        if obj.tipo == 'IMAGEM':
            return format_html(
                '<a href="{0}" target="_blank"><img src="{0}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 4px;" /></a>',
                obj.arquivo.url
            )
        return format_html('<a href="{0}" target="_blank">🎬 Ver Vídeo</a>', obj.arquivo.url)


# 2. Inline de Fotografias dentro do EnvolvidoAdmin
class EnvolvidoFotoInline(admin.TabularInline):
    model = EnvolvidoFoto
    extra = 1
    fields = ('preview_foto', 'foto', 'observacao', 'boletim_origem', 'enviado_por', 'created_at')
    readonly_fields = ('preview_foto', 'created_at')

    @admin.display(description='Prévia')
    def preview_foto(self, obj):
        if obj.pk and obj.foto:
            return format_html(
                '<a href="{0}" target="_blank"><img src="{0}" style="width: 55px; height: 70px; object-fit: cover; border-radius: 4px;" /></a>',
                obj.foto.url
            )
        return "—"


@admin.register(Envolvido)
class EnvolvidoAdmin(admin.ModelAdmin):
    inlines = [EnvolvidoFotoInline]
    # Deixa todos os inputs de texto (CharField) visualmente em MAIÚSCULO no Admin
    formfield_overrides = {
        models.CharField: {
            'widget': forms.TextInput(attrs={'style': 'text-transform: uppercase;'})
        },
        models.TextField: {
            'widget': forms.Textarea(attrs={'style': 'text-transform: uppercase;'})
        },
    }

    # Colunas exibidas na listagem principal
    list_display = ('nome', 'alcunha', 'cpf', 'identidade', 'telefone', 'cidade', 'uf')
    
    # Campos clicáveis que abrem o registro
    list_display_links = ('nome',)
    
    # Barra de pesquisa (busca por nome, CPF, identidade ou nome da mãe)
    search_fields = ('nome', 'alcunha', 'cpf', 'identidade', 'mae')
    
    # Filtros na barra lateral direita
    list_filter = ('sexo', 'estadocivil', 'uf', 'cidade')
    
    # Campos apenas de leitura
    readonly_fields = ('created_at', 'updated_at')

    # Organização dos campos em seções no formulário de edição
    fieldsets = (
        ('Identificação Pessoal', {
            'fields': (
                ('nome', 'alcunha', 'sexo'),
                ('datanascimento', 'estadocivil'),
                ('pai', 'mae'),
                ('naturalidade', 'escolaridade', 'ocupacao_atual'),
            )
        }),
        ('Documentação', {
            'fields': (
                ('cpf', 'identidade', 'orgao_expedidor'),
            )
        }),
        ('Contato e Endereço', {
            'fields': (
                ('telefone', 'email'),
                ('cep', 'endereco', 'numero'),
                ('complemento', 'bairro'),
                ('cidade', 'uf'),
            )
        }),
        ('Registros do Sistema', {
            'classes': ('collapse',),  # Seção recolhida por padrão
            'fields': (('created_at', 'updated_at'),)
        }),
    )


class BoletimEnvolvimentoInline(admin.TabularInline):
    model = BoletimEnvolvimento
    extra = 1
    autocomplete_fields = ['envolvido']
    fields = ('envolvido', 'tipo_envolvimento', 'conduzido_delegacia', 'resistencia_abordagem', 'uso_algemas')


class BoletimVeiculoInline(admin.TabularInline):
    model = BoletimVeiculo
    extra = 1
    autocomplete_fields = ['veiculo']
    fields = ('veiculo', 'procedimento_adotado')


@admin.register(Boletim)
class BoletimAdmin(admin.ModelAdmin):
    # Tabelas filhas dentro da tela do Boletim
    inlines = [BoletimEnvolvimentoInline, BoletimVeiculoInline, BoletimMidiaInline]
        
   
    # Deixa todos os inputs de texto visualmente em MAIÚSCULO no Admin
    formfield_overrides = {
        models.CharField: {
            'widget': forms.TextInput(attrs={'style': 'text-transform: uppercase;'})
        },
        models.TextField: {
            'widget': forms.Textarea(attrs={'style': 'text-transform: uppercase;'})
        },
    }

    # Colunas exibidas na listagem principal
    list_display = (
        'numero_boletim',
        'tipo_boletim',
        'status',
        'data_hora_inicio',
        'tipificacao_ocorrencia',
        'bairro_dofato',
        'relatorgcm',
    )

    # Campos clicáveis que abrem o registro
    list_display_links = ('numero_boletim', 'tipificacao_ocorrencia')

    # Barra de pesquisa
    search_fields = (
        'numero_boletim',
        'numero_reds',
        'tipificacao_ocorrencia',
        'endereco_dofato',
        'bairro_dofato',
        'relatorgcm__nome_guerra',
        'relatorgcm__matricula',
    )

    # Filtros na barra lateral direita
    list_filter = ('status', 'tipo_boletim', 'acionamento', 'bairro_dofato', 'data_emissao')

    # Navegação rápida por datas no topo da listagem
    date_hierarchy = 'data_hora_inicio'

    # Duas caixas lado a lado para selecionar os GCMs da guarnição
    filter_horizontal = ('guarnicao',)

    # Busca rápida para Relator e Coordenador (exige search_fields no GcmAdmin, que você já tem!)
    autocomplete_fields = ('relatorgcm', 'coordenar_turno')



    # Campos apenas de leitura
    readonly_fields = ('created_at', 'updated_at')

    # Organização dos campos em seções no formulário de edição
    fieldsets = (
        ('Identificação do Boletim', {
            'fields': (
                ('tipo_boletim', 'status'),
                ('numero_boletim', 'numero_folha', 'numero_reds'),
                ('data_emissao', 'destinatario'),
                'tipificacao_ocorrencia',
            )
        }),
        ('Dados e Local do Fato', {
            'fields': (
                ('acionamento', 'descricao_natureza'),
                ('data_hora_inicio', 'data_hora_acionamento', 'data_hora_final'),
                ('orgao', 'setor'),
                ('endereco_dofato', 'numero_dofato', 'complemento'),
                ('bairro_dofato', 'cidade_dofato', 'uf_dofato'),
            )
        }),
        ('Histórico da Ocorrência', {
            'fields': ('historico',)
        }),
        ('Relator, Coordenação e Guarnição', {
            'fields': (
                ('relatorgcm', 'coordenar_turno'),
                ('relator_ocupacao_atual', 'relator_documento'),
                'guarnicao',
            )
        }),
        ('Autoridade Recebedora', {
            'fields': (
                ('autoridadenome', 'autoridadedocumento', 'data_recebimento_autoridade'),
            )
        }),
        ('Registros do Sistema', {
            'classes': ('collapse',),
            'fields': (('created_at', 'updated_at'),)
        }),
    )

# 3. Auditoria dos Termos de Compromisso assinados pelos GCMs (Somente Leitura)
@admin.register(TermoAceiteMidia)
class TermoAceiteMidiaAdmin(admin.ModelAdmin):
    list_display = ('gcm', 'versao_termo', 'ip_aceite', 'aceito_em')
    search_fields = ('gcm__nome', 'gcm__nome_guerra', 'gcm__matricula', 'ip_aceite')
    readonly_fields = ('gcm', 'versao_termo', 'ip_aceite', 'aceito_em')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False