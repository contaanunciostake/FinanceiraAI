import { useState, useEffect, useCallback } from 'react';
import api from '../services/api';

const usePushNotifications = () => {
  const [isSupported, setIsSupported] = useState(false);
  const [isSubscribed, setIsSubscribed] = useState(false);
  const [permission, setPermission] = useState('default');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Verificar suporte
  useEffect(() => {
    const supported = 'serviceWorker' in navigator && 'PushManager' in window;
    setIsSupported(supported);

    if (supported) {
      setPermission(Notification.permission);
      checkSubscription();
    }
  }, []);

  // Verificar se ja esta inscrito
  const checkSubscription = async () => {
    try {
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.getSubscription();
      setIsSubscribed(!!subscription);
    } catch (err) {
      console.error('Erro ao verificar subscription:', err);
    }
  };

  // Registrar Service Worker
  const registerServiceWorker = async () => {
    if (!('serviceWorker' in navigator)) {
      throw new Error('Service Worker nao suportado');
    }

    try {
      const registration = await navigator.serviceWorker.register('/sw.js');
      console.log('Service Worker registrado:', registration);
      return registration;
    } catch (err) {
      console.error('Erro ao registrar Service Worker:', err);
      throw err;
    }
  };

  // Solicitar permissao e inscrever
  const subscribe = useCallback(async () => {
    if (!isSupported) {
      setError('Push notifications nao suportadas neste navegador');
      return false;
    }

    setLoading(true);
    setError(null);

    try {
      // Solicitar permissao
      const permissionResult = await Notification.requestPermission();
      setPermission(permissionResult);

      if (permissionResult !== 'granted') {
        setError('Permissao para notificacoes negada');
        setLoading(false);
        return false;
      }

      // Registrar service worker
      await registerServiceWorker();
      const registration = await navigator.serviceWorker.ready;

      // Buscar chave VAPID do backend
      const { data: vapidData } = await api.get('/mercadopago/push/vapid-key');
      const vapidPublicKey = vapidData.publicKey;

      if (!vapidPublicKey) {
        throw new Error('Chave VAPID nao configurada no servidor');
      }

      // Converter chave para Uint8Array
      const applicationServerKey = urlBase64ToUint8Array(vapidPublicKey);

      // Inscrever no push manager
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey
      });

      console.log('Push subscription:', subscription);

      // Enviar subscription para o backend
      await api.post('/mercadopago/push/subscribe', subscription.toJSON());

      setIsSubscribed(true);
      setLoading(false);
      return true;

    } catch (err) {
      console.error('Erro ao inscrever:', err);
      setError(err.message);
      setLoading(false);
      return false;
    }
  }, [isSupported]);

  // Cancelar inscricao
  const unsubscribe = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.getSubscription();

      if (subscription) {
        // Notificar backend
        await api.post('/mercadopago/push/unsubscribe', {
          endpoint: subscription.endpoint
        });

        // Cancelar no navegador
        await subscription.unsubscribe();
      }

      setIsSubscribed(false);
      setLoading(false);
      return true;

    } catch (err) {
      console.error('Erro ao cancelar inscricao:', err);
      setError(err.message);
      setLoading(false);
      return false;
    }
  }, []);

  // Enviar notificacao de teste
  const sendTest = useCallback(async () => {
    try {
      const { data } = await api.post('/mercadopago/push/test');
      return data;
    } catch (err) {
      console.error('Erro ao enviar teste:', err);
      throw err;
    }
  }, []);

  return {
    isSupported,
    isSubscribed,
    permission,
    loading,
    error,
    subscribe,
    unsubscribe,
    sendTest,
    checkSubscription
  };
};

// Funcao auxiliar para converter chave VAPID
function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding)
    .replace(/-/g, '+')
    .replace(/_/g, '/');

  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);

  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }

  return outputArray;
}

export default usePushNotifications;
