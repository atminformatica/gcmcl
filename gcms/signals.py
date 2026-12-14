from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver

User = get_user_model()

@receiver(post_save, sender=User)
def notificar_novo_usuario_superuser(sender, instance, created, **kwargs):
    """Envia e-mail aos superusuários quando um novo usuário é criado no sistema."""
    if not created:
        return

    emails_superusers = list(
        User.objects.filter(is_superuser=True, is_active=True)
        .exclude(email='')
        .values_list('email', flat=True)
    )

    if not emails_superusers:
        return

    assunto = f'[GCM Digital] Novo usuário aguardando aprovação: {instance.username}'
    mensagem = (
        f'Olá,\n\n'
        f'Um novo usuário acabou de ser cadastrado no sistema GCM Digital:\n\n'
        f'• Usuário (Login): {instance.username}\n'
        f'• Nome: {instance.get_full_name() or "Não informado"}\n'
        f'• E-mail: {instance.email or "Não informado"}\n\n'
        f'Acesse o painel administrativo (/admin/) para verificar os dados e incluí-lo no grupo "GCM", '
        f'liberando assim o preenchimento da sua ficha cadastral.\n\n'
        f'Atenciosamente,\n'
        f'Sistema GCM Digital - Conselheiro Lafaiete'
    )

    send_mail(
        subject=assunto,
        message=mensagem,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', None),
        recipient_list=emails_superusers,
        fail_silently=True,
    )
