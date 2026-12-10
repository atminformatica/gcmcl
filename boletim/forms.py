from django import forms
import os
from django import forms
from .models import Boletim, Envolvido, BoletimEnvolvimento, Veiculo, BoletimVeiculo, BoletimMidia, EnvolvidoFoto


class BoletimMidiaForm(forms.ModelForm):
    class Meta:
        model = BoletimMidia
        fields = ['arquivo', 'descricao']
        widgets = {
            'arquivo': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/png,image/webp,video/mp4,video/quicktime,video/webm',
            }),
            'descricao': forms.TextInput(attrs={
                'class': 'form-control text-uppercase',
                'placeholder': 'Ex: Dano na viatura, objeto apreendido, filmagem...',
                'oninput': 'this.value = this.value.toUpperCase()',
            }),
        }

    def clean_arquivo(self):
        arquivo = self.cleaned_data.get('arquivo')
        if not arquivo:
            raise forms.ValidationError('Selecione uma foto ou vídeo.')

        # Limite máximo de 30 MB
        limite_bytes = 30 * 1024 * 1024
        if arquivo.size > limite_bytes:
            tamanho_mb = round(arquivo.size / (1024 * 1024), 1)
            raise forms.ValidationError(f'O arquivo possui {tamanho_mb} MB. O limite máximo permitido é 30 MB.')

        ext = os.path.splitext(arquivo.name)[1].lower()
        extensoes_permitidas = ['.jpg', '.jpeg', '.png', '.webp', '.mp4', '.mov', '.webm']
        if ext not in extensoes_permitidas:
            raise forms.ValidationError('Formato não suportado. Envie apenas JPG, PNG, WEBP, MP4, MOV ou WEBM.')

        return arquivo


class EnvolvidoFotoForm(forms.ModelForm):
    class Meta:
        model = EnvolvidoFoto
        fields = ['foto', 'observacao']
        widgets = {
            'foto': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/png,image/webp',
            }),
            'observacao': forms.TextInput(attrs={
                'class': 'form-control text-uppercase',
                'placeholder': 'Ex: Rosto frontal, tatuagem braço direito...',
                'oninput': 'this.value = this.value.toUpperCase()',
            }),
        }

    def clean_foto(self):
        foto = self.cleaned_data.get('foto')
        if not foto:
            raise forms.ValidationError('Selecione uma fotografia.')

        # Limite de 10 MB antes da compressão automática do Pillow
        limite_bytes = 10 * 1024 * 1024
        if foto.size > limite_bytes:
            raise forms.ValidationError('A imagem excede o limite de 10 MB.')

        return foto


class VeiculoForm(forms.ModelForm):
    class Meta:
        model = Veiculo
        fields = [
            'placa',
            'uf',
            'marca_modelo',
            'cor',
            'categoria',
            'ano_fabricacao',
            'ano_modelo',
            'chassi',
            'numero_motor',            
        ]
        widgets = {
            'placa': forms.TextInput(attrs={'class': 'form-control font-monospace', 'placeholder': 'ABC1D23', 'maxlength': '8'}),
            'uf': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'MG', 'maxlength': '2'}),
            'marca_modelo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: VW / GOL 1.0'}),
            'cor': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: PRATA'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'ano_fabricacao': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '2020'}),
            'ano_modelo': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '2021'}),
            'chassi': forms.TextInput(attrs={'class': 'form-control font-monospace', 'placeholder': 'Chassi (17 dígitos)', 'maxlength': '20'}),
            'numero_motor': forms.TextInput(attrs={'class': 'form-control font-monospace', 'placeholder': 'Nº do Motor'}),
        }

    def clean_placa(self):
        placa = self.cleaned_data.get('placa')
        if placa:
            placa_limpa = placa.replace('-', '').replace(' ', '').strip().upper()
            return placa_limpa if placa_limpa else None
        return None

    def clean_chassi(self):
        chassi = self.cleaned_data.get('chassi')
        if chassi:
            chassi_limpo = chassi.replace(' ', '').strip().upper()
            return chassi_limpo if chassi_limpo else None
        return None

    def clean_numero_motor(self):
        motor = self.cleaned_data.get('numero_motor')
        if motor:
            motor_limpo = motor.replace(' ', '').strip().upper()
            return motor_limpo if motor_limpo else None
        return None


class BoletimVeiculoForm(forms.ModelForm):
    class Meta:
        model = BoletimVeiculo
        fields = [
            'procedimento_adotado',
            'situacao_veiculo', 
            'avarias', 
            'observacoes'
        ]
        widgets = {
            'procedimento_adotado': forms.Select(attrs={'class': 'form-select'}),
            'situacao_veiculo': forms.Select(attrs={'class': 'form-select'}),
            'avarias': forms.Textarea(attrs={
                'class': 'form-control text-uppercase',
                'rows': 2,
                'placeholder': 'Ex: Para-choque dianteiro amassado, farol esquerdo quebrado...',
                'oninput': 'this.value = this.value.toUpperCase()'
            }),
            'observacoes': forms.Textarea(attrs={
                'class': 'form-control text-uppercase',
                'rows': 2,
                'placeholder': 'Ex: Veículo entregue ao condutor habilitado, chave no pátio...',
                'oninput': 'this.value = this.value.toUpperCase()'
            }),
        }


class EnvolvidoForm(forms.ModelForm):
    class Meta:
        model = Envolvido
        fields = [
            'nome',
            'alcunha',
            'cpf',
            'identidade',
            'orgao_expedidor',
            'datanascimento',
            'sexo',
            'telefone',
            'mae',
            'pai',
            'cep',
            'endereco',
            'numero',
            'complemento',
            'bairro',
            'cidade',
            'uf',
            'naturalidade',
            'estadocivil',
            'ocupacao_atual',
            'email',
            'escolaridade',
        ]
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome completo'}),
            'alcunha': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Alcunha'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '000.000.000-00', 'maxlength': '14'}),
            'identidade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'RG'}),
            'orgao_expedidor': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: SSP/MG'}),
            'datanascimento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'sexo': forms.Select(attrs={'class': 'form-select'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(31) 99999-9999'}),
            'mae': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome da mãe'}),
            'pai': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do pai'}),
            'cep': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'CEP', 'maxlength': '9'}),
            'endereco': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Rua / Avenida'}),
            'numero': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nº'}),
            'complemento': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apto / Casa'}),
            'bairro': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Bairro'}),
            'cidade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Cidade'}),
            'uf': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'MG', 'maxlength': '2'}),
            'naturalidade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Naturalidade', 'maxlength': '100'}),
            'estadocivil': forms.Select(attrs={'class': 'form-select'}),
            'ocupacao_atual': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ocupação atual', 'maxlength': '100'}),
            'email': forms.EmailInput(attrs={'class': 'form-control','placeholder': 'exemplo@email.com',}),
            'escolaridade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Escolaridade', 'maxlength': '50'}),
        }
    
    '''validacao se tem 11 digitos o cpf'''
    def clean_cpf(self):
        cpf = self.cleaned_data.get('cpf')
        if cpf:
            cpf_limpo = ''.join(filter(str.isdigit, cpf))
            if not cpf_limpo:
                return None
            if len(cpf_limpo) != 11:
                raise forms.ValidationError('O CPF deve conter exatamente 11 dígitos.')
            return cpf_limpo
        return None

    def clean_cep(self):
        cep = self.cleaned_data.get('cep')
        if cep:
            return ''.join(filter(str.isdigit, cep))
        return ''

    def clean_telefone(self):
        telefone = self.cleaned_data.get('telefone')
        if telefone:
            return ''.join(filter(str.isdigit, telefone))
        return ''


class BoletimEnvolvimentoForm(forms.ModelForm):
    class Meta:
        model = BoletimEnvolvimento
        fields = [
            'tipo_envolvimento',
            'conduzido_delegacia',
            'resistencia_abordagem',
            'uso_algemas',
        ]
        widgets = {
            'tipo_envolvimento': forms.Select(attrs={'class': 'form-select'}),
            'conduzido_delegacia': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
            'resistencia_abordagem': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
            'uso_algemas': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
        }


class BoletimForm(forms.ModelForm):
    class Meta:
        model = Boletim

        fields = [
            'tipo_boletim',
            # 'status',
            'numero_boletim',
            'numero_folha',
            'destinatario',
            'data_emissao',
            'numero_reds',
            'tipificacao_ocorrencia',
            'acionamento',
            'data_hora_inicio',
            'data_hora_acionamento',
            'data_hora_final',
            'descricao_natureza',
            'orgao',
            'setor',
            'endereco_dofato',
            'numero_dofato',
            'complemento',
            'bairro_dofato',
            'cidade_dofato',
            'uf_dofato',
            'historico',
            'relatorgcm',
            'relator_ocupacao_atual',
            'relator_documento',
            'coordenar_turno',
            # 'guarnicao',
            'autoridadenome',
            'autoridadedocumento',
            'data_recebimento_autoridade',
        ]

        widgets = {
            'tipo_boletim': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'numero_boletim': forms.TextInput(attrs={'class': 'form-control'}),
            'numero_folha': forms.TextInput(attrs={'class': 'form-control'}),
            'destinatario': forms.TextInput(attrs={'class': 'form-control'}),
            'data_emissao': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'numero_reds': forms.TextInput(attrs={'class': 'form-control'}),
            'tipificacao_ocorrencia': forms.TextInput(attrs={'class': 'form-control'}),
            'acionamento': forms.Select(attrs={'class': 'form-select'}),
            'data_hora_inicio': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'data_hora_acionamento': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'data_hora_final': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'descricao_natureza': forms.TextInput(attrs={'class': 'form-control'}),
            'orgao': forms.TextInput(attrs={'class': 'form-control'}),
            'setor': forms.TextInput(attrs={'class': 'form-control'}),
            'endereco_dofato': forms.TextInput(attrs={'class': 'form-control'}),
            'numero_dofato': forms.TextInput(attrs={'class': 'form-control'}),
            'complemento': forms.TextInput(attrs={'class': 'form-control'}),
            'bairro_dofato': forms.TextInput(attrs={'class': 'form-control'}),
            'cidade_dofato': forms.TextInput(attrs={'class': 'form-control'}),
            'uf_dofato': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 2}),
            'historico': forms.Textarea(attrs={'class': 'form-control', 'rows': 6}),
            'relatorgcm': forms.Select(attrs={'class': 'form-select'}),
            'relator_ocupacao_atual': forms.TextInput(attrs={'class': 'form-control'}),
            'relator_documento': forms.TextInput(attrs={'class': 'form-control'}),
            'coordenar_turno': forms.Select(attrs={'class': 'form-select'}),
            'guarnicao': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
            'autoridadenome': forms.TextInput(attrs={'class': 'form-control'}),
            'autoridadedocumento': forms.TextInput(attrs={'class': 'form-control'}),
            'data_recebimento_autoridade': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
        }

        labels = {
            'tipo_boletim': 'Tipo de Boletim',
            'status': 'Status',
            'numero_boletim': 'Boletim Nº',
            'numero_folha': 'Folha Nº',
            'destinatario': 'Destinatário',
            'data_emissao': 'Data de Emissão',
            'numero_reds': 'Número REDS',
            'tipificacao_ocorrencia': 'Tipificação da Ocorrência',
            'acionamento': 'Acionamento',
            'data_hora_inicio': 'Data/Hora Início',
            'data_hora_acionamento': 'Data/Hora Acionamento',
            'data_hora_final': 'Data/Hora Final',
            'descricao_natureza': 'Descrição da Natureza',
            'orgao': 'Órgão',
            'setor': 'Setor',
            'endereco_dofato': 'Endereço do Fato',
            'numero_dofato': 'Número',
            'complemento': 'Complemento',
            'bairro_dofato': 'Bairro',
            'cidade_dofato': 'Cidade',
            'uf_dofato': 'UF',
            'historico': 'Histórico da Ocorrência',
            'relatorgcm': 'GCM Relator',
            'relator_ocupacao_atual': 'Cargo do Relator',
            'relator_documento': 'Documento do Relator',
            'coordenar_turno': 'Coordenador do Turno',
            'guarnicao': 'Guarnição / Apoio',
            'autoridadenome': 'Autoridade Recebedora',
            'autoridadedocumento': 'Documento da Autoridade',
            'data_recebimento_autoridade': 'Data de Recebimento',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in ['relatorgcm', 'relator_ocupacao_atual', 'relator_documento']:
            if campo in self.fields:
                self.fields[campo].disabled = True
                
    def clean_numero_boletim(self):
        numero = self.cleaned_data.get('numero_boletim')
        if numero:
            numero_limpo = numero.strip().upper()
            return numero_limpo if numero_limpo else None
        return None

    def clean_numero_reds(self):
        reds = self.cleaned_data.get('numero_reds')
        if reds:
            reds_limpo = reds.strip().upper()
            return reds_limpo if reds_limpo else None
        return None

