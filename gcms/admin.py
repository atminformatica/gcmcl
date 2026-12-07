from django.contrib import admin
from django.db import models
from django import forms
from django.utils.html import format_html
from .models import Gcm

@admin.register(Gcm)
class GcmAdmin(admin.ModelAdmin):
    # Deixa todos os inputs de texto (CharField) visualmente em MAIÚSCULO no Admin
    formfield_overrides = {
        models.CharField: {
            'widget': forms.TextInput(attrs={'style': 'text-transform: uppercase;'})
        },
        models.TextField: {
            'widget': forms.Textarea(attrs={'style': 'text-transform: uppercase;'})
        },
    }

    # Colunas exibidas na listagem principal (incluindo miniatura da foto)
    list_display = ('miniatura_foto', 'nome_guerra', 'nome', 'matricula', 'telefone', 'tipo_sangue', 'cnh_vencimento')
    
    # Campos clicáveis que abrem o registo
    list_display_links = ('miniatura_foto', 'nome_guerra', 'nome')
    
    # Barra de pesquisa (busca por nome, nome de guerra, CPF ou utilizador)
    search_fields = ('nome', 'nome_guerra', 'matricula', 'cpf', 'cnh', 'user__username')
    
    # Filtros na barra lateral direita
    list_filter = ('sexo', 'estadocivil', 'tipo_sangue', 'uf')
    
    # Campo de busca rápida para associar o User
    raw_id_fields = ('user',)
    
    # Campos apenas de leitura (incluindo a prévia visual da foto)
    readonly_fields = ('preview_foto', 'created_at', 'updated_at')

    # Organização dos campos em secções no formulário de edição
    fieldsets = (
        ('Acesso ao Sistema e Foto', {
            'fields': ('user', ('foto', 'preview_foto'))
        }),
        ('Identificação Pessoal', {
            'fields': (
                ('nome', 'nome_guerra'),
                ('sexo', 'datanascimento', 'estadocivil'),
                ('pai', 'mae'),
                ('naturalidade', 'tipo_sangue'),
            )
        }),
        ('Documentação', {
            'fields': (
                ('cpf', 'identidade', 'orgao_expedidor'),
                ('cnh', 'matricula', 'cnh_vencimento'),
            )
        }),
        ('Contacto e Endereço', {
            'fields': (
                ('telefone', 'email'),
                ('cep', 'endereco', 'numero'),
                ('complemento', 'bairro'),
                ('cidade', 'uf'),
            )
        }),
        ('Dados Profissionais e Formação', {
            'fields': ('ocupacao_atual', 'escolaridade', 'cursos')
        }),
        ('Registos do Sistema', {
            'classes': ('collapse',),
            'fields': (('created_at', 'updated_at'),)
        }),
    )

    @admin.display(description='Foto')
    def miniatura_foto(self, obj):
        if obj.foto:
            return format_html(
                '<img src="{}" style="width: 30px; height: 40px; object-fit: cover; border-radius: 4px; border: 1px solid #ccc;" />',
                obj.foto.url
            )
        return "Sem foto"

    @admin.display(description='Prévia 3x4')
    def preview_foto(self, obj):
        if obj.foto:
            return format_html(
                '<img src="{}" style="width: 90px; height: 120px; object-fit: cover; border-radius: 6px; border: 1px solid #ccc;" />',
                obj.foto.url
            )
        return "Nenhuma foto enviada"
