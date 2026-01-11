import os
import json
from pywebpush import webpush, WebPushException
from typing import Dict, Any, List

class PushNotificationService:
    def __init__(self):
        self.vapid_private_key = os.getenv('VAPID_PRIVATE_KEY')
        self.vapid_public_key = os.getenv('VAPID_PUBLIC_KEY')
        self.vapid_claims = {
            "sub": f"mailto:{os.getenv('VAPID_EMAIL', 'admin@financeiraai.com')}"
        }

    def enviar_notificacao(self, subscription: Dict[str, Any], payload: Dict[str, Any]) -> bool:
        """Envia uma notificacao push para uma subscription"""
        if not self.vapid_private_key:
            print("VAPID_PRIVATE_KEY nao configurada")
            return False

        try:
            webpush(
                subscription_info={
                    "endpoint": subscription["endpoint"],
                    "keys": {
                        "p256dh": subscription["p256dh_key"],
                        "auth": subscription["auth_key"]
                    }
                },
                data=json.dumps(payload),
                vapid_private_key=self.vapid_private_key,
                vapid_claims=self.vapid_claims
            )
            return True
        except WebPushException as e:
            print(f"Erro ao enviar push: {e}")
            if e.response and e.response.status_code == 410:
                # Subscription expirou, precisa remover
                return False
            return False

    def enviar_para_usuario(self, db_session, usuario_id: int, payload: Dict[str, Any]) -> int:
        """Envia notificacao para todas as subscriptions de um usuario"""
        from models import PushSubscription

        subscriptions = db_session.query(PushSubscription).filter_by(
            usuario_id=usuario_id,
            ativo=True
        ).all()

        enviados = 0
        for sub in subscriptions:
            sucesso = self.enviar_notificacao({
                "endpoint": sub.endpoint,
                "p256dh_key": sub.p256dh_key,
                "auth_key": sub.auth_key
            }, payload)

            if sucesso:
                enviados += 1
            else:
                # Marcar subscription como inativa se falhou
                sub.ativo = False

        db_session.commit()
        return enviados

    def enviar_para_todos(self, db_session, payload: Dict[str, Any]) -> int:
        """Envia notificacao para todas as subscriptions ativas"""
        from models import PushSubscription

        subscriptions = db_session.query(PushSubscription).filter_by(ativo=True).all()

        enviados = 0
        for sub in subscriptions:
            sucesso = self.enviar_notificacao({
                "endpoint": sub.endpoint,
                "p256dh_key": sub.p256dh_key,
                "auth_key": sub.auth_key
            }, payload)

            if sucesso:
                enviados += 1
            else:
                sub.ativo = False

        db_session.commit()
        return enviados

    def notificar_nova_despesa(self, db_session, usuario_id: int, despesa: Dict[str, Any], saldo_restante: float):
        """Envia notificacao de nova despesa registrada"""
        payload = {
            "title": "Nova compra registrada!",
            "body": f"{despesa['descricao']} - R$ {despesa['valor']:.2f}",
            "icon": "/icons/icon-192.png",
            "badge": "/icons/badge-72.png",
            "tag": f"despesa-{despesa.get('id', 'new')}",
            "data": {
                "tipo": "nova_despesa",
                "despesa": despesa,
                "saldo_restante": saldo_restante,
                "url": "/despesas"
            },
            "actions": [
                {"action": "ver", "title": "Ver detalhes"},
                {"action": "fechar", "title": "Fechar"}
            ]
        }

        return self.enviar_para_usuario(db_session, usuario_id, payload)
