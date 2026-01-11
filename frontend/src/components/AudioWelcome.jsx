import React, { useState, useEffect, useRef } from 'react';
import { Loader2, DollarSign, TrendingUp, Shield, Sparkles } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

// Detecta se está acessando via IP local ou localhost
const API_URL = window.location.hostname === 'localhost'
  ? 'http://localhost:5000'
  : `http://${window.location.hostname}:5000`;

// Componente de animação de toque (Touch Hint Animation)
const TouchHintAnimation = () => {
  return (
    <div className="flex flex-col items-center gap-3">
      {/* Container da animação */}
      <div className="relative w-16 h-16">
        {/* Círculos de ripple (ondas) */}
        <motion.div
          className="absolute inset-0 rounded-full border-2 border-emerald-400/30"
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{
            scale: [0.8, 1.5, 1.8],
            opacity: [0, 0.5, 0],
          }}
          transition={{
            duration: 2,
            repeat: Infinity,
            ease: "easeOut",
          }}
        />
        <motion.div
          className="absolute inset-0 rounded-full border-2 border-emerald-400/20"
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{
            scale: [0.8, 1.3, 1.6],
            opacity: [0, 0.4, 0],
          }}
          transition={{
            duration: 2,
            repeat: Infinity,
            ease: "easeOut",
            delay: 0.3,
          }}
        />

        {/* Dedo animado */}
        <motion.div
          className="absolute inset-0 flex items-center justify-center"
          initial={{ y: -10, opacity: 0 }}
          animate={{
            y: [-10, 0, 0, -10],
            opacity: [0, 1, 1, 0],
          }}
          transition={{
            duration: 2,
            repeat: Infinity,
            ease: "easeInOut",
            times: [0, 0.3, 0.7, 1],
          }}
        >
          {/* Ícone de dedo tocando */}
          <svg
            width="32"
            height="32"
            viewBox="0 0 24 24"
            fill="none"
            className="text-emerald-400"
          >
            {/* Dedo indicador minimalista */}
            <motion.path
              d="M12 2C10.9 2 10 2.9 10 4V11.5C10 11.5 8.5 10.5 7 10.5C5.5 10.5 5 11.5 5 12.5C5 13.5 6 14.5 7 15.5L10 18.5C10.5 19 11.5 20 13 20H17C19 20 20 18.5 20 17V10C20 8.9 19.1 8 18 8C17.5 8 17 8.2 16.6 8.5C16.4 7.6 15.6 7 14.7 7C14.2 7 13.8 7.2 13.4 7.5C13.2 6.6 12.4 6 11.5 6C11.2 6 10.9 6.1 10.6 6.2C10.5 4.4 9.4 3 8 3"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 1, repeat: Infinity, repeatDelay: 1 }}
            />
            {/* Ponto de toque */}
            <motion.circle
              cx="12"
              cy="12"
              r="3"
              fill="currentColor"
              initial={{ scale: 0, opacity: 0 }}
              animate={{
                scale: [0, 1.2, 1, 0],
                opacity: [0, 1, 1, 0],
              }}
              transition={{
                duration: 2,
                repeat: Infinity,
                times: [0, 0.3, 0.7, 1],
              }}
            />
          </svg>
        </motion.div>

        {/* Ponto central de toque */}
        <motion.div
          className="absolute top-1/2 left-1/2 w-3 h-3 -ml-1.5 -mt-1.5 rounded-full bg-emerald-400"
          animate={{
            scale: [1, 1.5, 1],
            opacity: [0.8, 0.4, 0.8],
          }}
          transition={{
            duration: 1.5,
            repeat: Infinity,
            ease: "easeInOut",
          }}
        />
      </div>

      {/* Texto com animação sutil */}
      <motion.p
        className="text-gray-400 text-sm font-medium"
        initial={{ opacity: 0 }}
        animate={{ opacity: [0.5, 1, 0.5] }}
        transition={{ duration: 2, repeat: Infinity }}
      >
        Toque para continuar
      </motion.p>
    </div>
  );
};

function AudioWelcome() {
  const [loadingStep, setLoadingStep] = useState(0);
  const [showLoader, setShowLoader] = useState(true);
  const [audioReady, setAudioReady] = useState(false);
  const audioRef = useRef(null);
  const audioContextRef = useRef(null);

  const loadingMessages = [
    { text: 'Conectando ao servidor...', icon: Loader2 },
    { text: 'Carregando dados financeiros...', icon: TrendingUp },
    { text: 'Sincronizando informacoes...', icon: DollarSign },
    { text: 'Preparando seu painel...', icon: Shield },
  ];

  useEffect(() => {
    preloadAudio();

    const interval = setInterval(() => {
      setLoadingStep(prev => {
        if (prev < loadingMessages.length - 1) {
          return prev + 1;
        }
        clearInterval(interval);
        setAudioReady(true);
        return prev;
      });
    }, 500);

    return () => clearInterval(interval);
  }, []);

  const preloadAudio = async () => {
    try {
      console.log('Preloading smart audio from:', API_URL);
      const token = localStorage.getItem('token');

      // Usar endpoint inteligente que decide qual audio tocar
      const headers = {};
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }

      const response = await fetch(`${API_URL}/api/audio/smart`, { headers });

      if (response.ok) {
        console.log('Smart audio response OK, creating blob...');
        const blob = await response.blob();
        console.log('Blob created:', blob.size, 'bytes, type:', blob.type);
        const audioUrl = URL.createObjectURL(blob);
        if (audioRef.current) {
          audioRef.current.src = audioUrl;
          audioRef.current.load();
          console.log('Audio loaded successfully');
        }
      } else {
        console.log('Smart audio response not OK, trying fallback...');
        // Fallback para boas-vindas simples
        const fallbackResponse = await fetch(`${API_URL}/api/audio/boas-vindas`);
        if (fallbackResponse.ok) {
          const blob = await fallbackResponse.blob();
          const audioUrl = URL.createObjectURL(blob);
          if (audioRef.current) {
            audioRef.current.src = audioUrl;
            audioRef.current.load();
          }
        }
      }
    } catch (error) {
      console.error('Audio pre-load error:', error);
    }
  };

  const playAudio = async () => {
    if (!audioRef.current) {
      console.log('No audio ref');
      return;
    }

    try {
      console.log('Playing audio, src:', audioRef.current.src);

      if (!audioContextRef.current) {
        audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
        console.log('AudioContext created');
      }

      if (audioContextRef.current.state === 'suspended') {
        await audioContextRef.current.resume();
        console.log('AudioContext resumed');
      }

      await audioRef.current.play();
      console.log('Audio playing!');
    } catch (error) {
      console.error('Audio play error:', error);
    }
  };

  const handleLoaderClick = async () => {
    try {
      if (!audioContextRef.current) {
        audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
      }
      await audioContextRef.current.resume();

      setShowLoader(false);
      setTimeout(() => playAudio(), 100);
    } catch (error) {
      console.log('Activation error:', error);
      setShowLoader(false);
    }
  };

  if (showLoader) {
    const CurrentIcon = loadingMessages[loadingStep].icon;
    const progress = ((loadingStep + 1) / loadingMessages.length) * 100;

    return (
      <motion.div
        className="fixed inset-0 z-[100] bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center cursor-pointer"
        onClick={handleLoaderClick}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
      >
        <div className="text-center px-8 max-w-md">
          {/* Logo com animação de entrada */}
          <motion.div
            className="mb-8"
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.5, ease: "easeOut" }}
          >
            <div className="w-20 h-20 mx-auto bg-emerald-500/20 rounded-2xl flex items-center justify-center mb-4 relative">
              <DollarSign size={40} className="text-emerald-400" />
              <motion.div
                className="absolute -top-1 -right-1"
                animate={{ rotate: [0, 15, -15, 0] }}
                transition={{ duration: 2, repeat: Infinity }}
              >
                <Sparkles size={16} className="text-yellow-400" />
              </motion.div>
            </div>
            <h1 className="text-2xl font-bold text-white">FinanceiraAI</h1>
            <p className="text-gray-500 text-sm mt-1">Gestao Financeira Inteligente</p>
          </motion.div>

          {/* Loading indicator */}
          <motion.div
            className="mb-8"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <div className="flex items-center justify-center gap-3 mb-4">
              <CurrentIcon
                size={20}
                className={`text-emerald-400 ${loadingStep < loadingMessages.length - 1 ? 'animate-spin' : ''}`}
              />
              <span className="text-gray-300">
                {loadingMessages[loadingStep].text}
              </span>
            </div>

            {/* Progress bar */}
            <div className="w-full h-1.5 bg-slate-700 rounded-full overflow-hidden">
              <motion.div
                className="h-full bg-gradient-to-r from-emerald-500 to-blue-500 rounded-full"
                initial={{ width: 0 }}
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.5 }}
              />
            </div>
          </motion.div>

          {/* Animação de toque */}
          <AnimatePresence>
            {audioReady && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                transition={{ duration: 0.5 }}
              >
                <TouchHintAnimation />
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <audio ref={audioRef} preload="auto" />
      </motion.div>
    );
  }

  return <audio ref={audioRef} />;
}

export default AudioWelcome;
