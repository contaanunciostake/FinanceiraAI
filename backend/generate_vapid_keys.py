#!/usr/bin/env python3
"""
Script para gerar chaves VAPID para Push Notifications.
Execute: python generate_vapid_keys.py
"""

from py_vapid import Vapid

def generate_keys():
    vapid = Vapid()
    vapid.generate_keys()

    print("\n=== Chaves VAPID Geradas ===\n")
    print("Adicione estas linhas ao seu arquivo .env:\n")
    print(f"VAPID_PUBLIC_KEY={vapid.public_key}")
    print(f"VAPID_PRIVATE_KEY={vapid.private_key}")
    print(f"VAPID_EMAIL=seu-email@exemplo.com")
    print("\n" + "="*40)
    print("\nIMPORTANTE: Guarde a chave privada em seguranca!")
    print("A chave publica sera usada no frontend para registrar subscriptions.")

if __name__ == "__main__":
    generate_keys()
