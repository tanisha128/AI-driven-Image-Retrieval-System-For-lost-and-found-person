import { useState, useEffect } from 'react';
import { MessageCircle, X, Send, AlertCircle } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import * as api from '../utils/api';

export default function Chatbot() {
  const location = useLocation();
  const [isOpen, setIsOpen] = useState(false);
  const [message, setMessage] = useState('');
  const [typing, setTyping] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isConfigured, setIsConfigured] = useState(true);
  const [messages, setMessages] = useState([
    {
      id: 1,
      text: 'Hello! I\'m your AI assistant powered by NVIDIA. How can I help you with Hope in Pixels today?',
      sender: 'bot',
      timestamp: new Date(),
    },
  ]);

  // Check chatbot status on mount
  useEffect(() => {
    const checkStatus = async () => {
      try {
        const response = await api.getChatbotStatus();
        if (response.success && response.data) {
          setIsConfigured(response.data.configured);
          if (!response.data.configured) {
            setMessages([{
              id: 1,
              text: 'AI assistant is not configured. Using basic responses.',
              sender: 'bot',
              timestamp: new Date(),
            }]);
          }
        }
      } catch (err) {
        console.error('Failed to check chatbot status:', err);
      }
    };
    checkStatus();
  }, []);

  // Don't show chatbot on login page
  if (location.pathname === '/') return null;

  const handleSendMessage = async () => {
    if (!message.trim()) return;

    const newMessage = {
      id: messages.length + 1,
      text: message,
      sender: 'user',
      timestamp: new Date(),
    };

    setMessages([...messages, newMessage]);
    const userMessage = message;
    setMessage('');
    setTyping(true);
    setError(null);

    try {
      // Build conversation history for context
      // Skip the first message (initial greeting) to avoid role alternation issues
      const conversationHistory = messages
        .slice(1) // Skip the initial bot greeting
        .map(msg => ({
          role: msg.sender === 'user' ? 'user' as const : 'assistant' as const,
          content: msg.text,
        }));

      // Call the AI API
      const response = await api.sendChatMessage({
        message: userMessage,
        conversation_history: conversationHistory,
      });

      console.log('Chatbot API Response:', JSON.stringify(response, null, 2));

      let botText = '';
      // Handle response - backend returns ChatResponse which has its own success field
      // The API wrapper may treat it as already wrapped or wrap it in data
      const chatData = response.data || response as any;
      
      if (chatData.response && chatData.success) {
        botText = chatData.response;
      } else if (chatData.error) {
        console.error('Backend error:', chatData.error);
        botText = getBotResponse(userMessage);
        setError('Using basic responses');
      } else {
        console.error('API call failed:', response);
        botText = getBotResponse(userMessage);
        setError('Using basic responses');
      }

      const botResponse = {
        id: messages.length + 2,
        text: botText,
        sender: 'bot',
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, botResponse]);
    } catch (err) {
      console.error('Chat error:', err);
      // Fallback to hardcoded responses
      const botResponse = {
        id: messages.length + 2,
        text: getBotResponse(userMessage),
        sender: 'bot',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, botResponse]);
      setError('Using basic responses');
    } finally {
      setTyping(false);
    }
  };

  const getBotResponse = (userMessage: string) => {
    const lowerMessage = userMessage.toLowerCase();

    if (lowerMessage.includes('status') || lowerMessage.includes('statistics')) {
      return 'Currently, we have multiple missing and found persons in our system. Check the dashboard for real-time statistics.';
    }
    if (lowerMessage.includes('report') || lowerMessage.includes('submit')) {
      return 'To report a missing person, use the "Report Missing" page. To report a found person, use the "Report Found" page. Both are accessible from the sidebar.';
    }
    if (lowerMessage.includes('match') || lowerMessage.includes('confidence')) {
      return 'Our AI matching algorithm uses facial recognition and considers multiple factors. A confidence score above 80% is considered a strong match.';
    }
    if (lowerMessage.includes('api') || lowerMessage.includes('endpoint')) {
      return 'You can explore all available API endpoints in the API Reference page. It includes interactive testing for all endpoints.';
    }
    return 'I can help you with system status, reporting procedures, match information, API documentation, and navigation. What would you like to know?';
  };

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <>
      {/* Collapsed Button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="fixed bottom-8 right-8 w-14 h-14 bg-blue-600 hover:bg-blue-700 text-white rounded-full shadow-lg flex items-center justify-center transition-all hover:scale-110 z-50"
          title="Open AI Assistant"
        >
          <MessageCircle className="w-6 h-6" />
        </button>
      )}

      {/* Expanded Chat Window */}
      {isOpen && (
        <div className="fixed bottom-8 right-8 w-80 h-[500px] bg-white rounded-xl shadow-2xl border border-gray-200 flex flex-col z-50">
          {/* Header */}
          <div className="bg-gradient-to-r from-blue-600 to-blue-700 p-4 rounded-t-xl flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-white/20 rounded-full flex items-center justify-center">
                <MessageCircle className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="text-white font-semibold">
                  AI Assistant {!isConfigured && '(Basic)'}
                </h3>
                <p className="text-xs text-blue-100">
                  {isConfigured ? 'Powered by NVIDIA' : 'Basic mode'}
                </p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="text-white hover:bg-white/20 p-1 rounded-lg transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Error Banner */}
          {error && (
            <div className="bg-yellow-50 border-b border-yellow-200 p-2 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-yellow-600" />
              <span className="text-xs text-yellow-700">{error}</span>
            </div>
          )}

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] rounded-lg p-3 ${
                    msg.sender === 'user'
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-900'
                  }`}
                >
                  <p className="text-sm">{msg.text}</p>
                  <p
                    className={`text-xs mt-1 ${
                      msg.sender === 'user' ? 'text-blue-100' : 'text-gray-500'
                    }`}
                  >
                    {formatTime(msg.timestamp)}
                  </p>
                </div>
              </div>
            ))}

            {/* Typing Indicator */}
            {typing && (
              <div className="flex justify-start">
                <div className="bg-gray-100 rounded-lg p-3">
                  <div className="flex gap-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Input */}
          <div className="p-4 border-t border-gray-200">
            <div className="flex gap-2">
              <input
                type="text"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                placeholder="Type your message..."
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
              />
              <button
                onClick={handleSendMessage}
                disabled={!message.trim()}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
