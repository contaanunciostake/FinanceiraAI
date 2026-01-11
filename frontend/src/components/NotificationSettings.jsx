import { useState } from 'react';
import { Bell, BellOff, CheckCircle, AlertCircle, Loader2, Send } from 'lucide-react';
import usePushNotifications from '../hooks/usePushNotifications';

const NotificationSettings = () => {
  const {
    isSupported,
    isSubscribed,
    permission,
    loading,
    error,
    subscribe,
    unsubscribe,
    sendTest
  } = usePushNotifications();

  const [testSent, setTestSent] = useState(false);
  const [testError, setTestError] = useState(null);

  const handleToggle = async () => {
    if (isSubscribed) {
      await unsubscribe();
    } else {
      await subscribe();
    }
  };

  const handleTest = async () => {
    setTestSent(false);
    setTestError(null);
    try {
      await sendTest();
      setTestSent(true);
      setTimeout(() => setTestSent(false), 3000);
    } catch (err) {
      setTestError('Erro ao enviar teste');
      setTimeout(() => setTestError(null), 3000);
    }
  };

  if (!isSupported) {
    return (
      <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
        <div className="flex items-center gap-3 text-gray-400">
          <BellOff className="w-5 h-5" />
          <span>Notificacoes nao suportadas neste navegador</span>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          {isSubscribed ? (
            <Bell className="w-5 h-5 text-emerald-400" />
          ) : (
            <BellOff className="w-5 h-5 text-gray-400" />
          )}
          <div>
            <h3 className="font-medium text-white">Notificacoes Push</h3>
            <p className="text-sm text-gray-400">
              Receba alertas em tempo real das suas compras
            </p>
          </div>
        </div>

        <button
          onClick={handleToggle}
          disabled={loading}
          className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
            isSubscribed ? 'bg-emerald-500' : 'bg-gray-600'
          } ${loading ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          {loading ? (
            <Loader2 className="w-4 h-4 text-white absolute left-1 animate-spin" />
          ) : (
            <span
              className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                isSubscribed ? 'translate-x-6' : 'translate-x-1'
              }`}
            />
          )}
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 text-red-400 text-sm mb-3">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {permission === 'denied' && (
        <div className="bg-red-900/30 border border-red-700 rounded-lg p-3 text-sm text-red-300 mb-3">
          <p className="font-medium">Notificacoes bloqueadas</p>
          <p className="text-red-400 mt-1">
            Voce precisa permitir notificacoes nas configuracoes do navegador.
          </p>
        </div>
      )}

      {isSubscribed && (
        <div className="mt-4 pt-4 border-t border-gray-700">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-emerald-400 text-sm">
              <CheckCircle className="w-4 h-4" />
              <span>Notificacoes ativas</span>
            </div>

            <button
              onClick={handleTest}
              disabled={loading}
              className="flex items-center gap-2 px-3 py-1.5 text-sm bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors"
            >
              <Send className="w-4 h-4" />
              Testar
            </button>
          </div>

          {testSent && (
            <p className="text-emerald-400 text-sm mt-2">
              Notificacao de teste enviada!
            </p>
          )}

          {testError && (
            <p className="text-red-400 text-sm mt-2">{testError}</p>
          )}

          <div className="mt-4 bg-gray-900/50 rounded-lg p-3">
            <p className="text-xs text-gray-500 mb-2">Exemplo de notificacao:</p>
            <div className="bg-gray-900 rounded-lg p-3 border border-gray-700">
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 bg-emerald-500 rounded-lg flex items-center justify-center text-white font-bold text-sm">
                  FC
                </div>
                <div>
                  <p className="font-medium text-white text-sm">Nova compra registrada!</p>
                  <p className="text-gray-400 text-sm">iFood - Almoco - R$ 45,90</p>
                  <p className="text-gray-500 text-xs mt-1">Saldo restante: R$ 1.234,10</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {!isSubscribed && permission !== 'denied' && (
        <div className="mt-3 text-sm text-gray-400">
          <p>Ao ativar, voce recebera notificacoes quando:</p>
          <ul className="mt-2 space-y-1 text-gray-500">
            <li>- Uma compra for detectada no Mercado Pago</li>
            <li>- Um pagamento PIX for realizado</li>
            <li>- Seu saldo for atualizado</li>
          </ul>
        </div>
      )}
    </div>
  );
};

export default NotificationSettings;
