// Service Worker para FinanceiraAI PWA
const CACHE_NAME = 'financeiraai-v1';

// Instalacao do Service Worker
self.addEventListener('install', (event) => {
  console.log('[SW] Instalando Service Worker...');
  self.skipWaiting();
});

// Ativacao do Service Worker
self.addEventListener('activate', (event) => {
  console.log('[SW] Service Worker ativado');
  event.waitUntil(clients.claim());
});

// Receber Push Notifications
self.addEventListener('push', (event) => {
  console.log('[SW] Push recebido:', event);

  let data = {
    title: 'FinanceiraAI',
    body: 'Nova notificacao',
    icon: '/icons/icon-192.png',
    badge: '/icons/badge-72.png',
    data: {}
  };

  if (event.data) {
    try {
      data = { ...data, ...event.data.json() };
    } catch (e) {
      data.body = event.data.text();
    }
  }

  const options = {
    body: data.body,
    icon: data.icon || '/icons/icon-192.png',
    badge: data.badge || '/icons/badge-72.png',
    tag: data.tag || 'financeiraai-notification',
    vibrate: [200, 100, 200],
    data: data.data,
    actions: data.actions || [],
    requireInteraction: true
  };

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});

// Click na notificacao
self.addEventListener('notificationclick', (event) => {
  console.log('[SW] Notificacao clicada:', event);

  event.notification.close();

  const data = event.notification.data || {};
  let url = '/';

  if (data.url) {
    url = data.url;
  } else if (data.tipo === 'nova_despesa') {
    url = '/despesas';
  }

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true })
      .then((clientList) => {
        // Se ja tem uma janela aberta, foca nela
        for (const client of clientList) {
          if (client.url.includes(self.location.origin) && 'focus' in client) {
            client.navigate(url);
            return client.focus();
          }
        }
        // Senao, abre uma nova janela
        if (clients.openWindow) {
          return clients.openWindow(url);
        }
      })
  );
});

// Fechar notificacao
self.addEventListener('notificationclose', (event) => {
  console.log('[SW] Notificacao fechada:', event);
});

// Mensagens do cliente
self.addEventListener('message', (event) => {
  console.log('[SW] Mensagem recebida:', event.data);

  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});
