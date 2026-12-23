import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import Navbar from '../components/Navbar';
import { chatService, getStoredUser } from '../services/api';

const INITIAL_GREETING = {
  id: 1,
  sender: 'bot',
  text: 'Hello! I am Guardian, your legal AI assistant. How can I help you with Indian Law today?'
};

const getUserStorageKey = (u) => {
  if (u && (u.email || u.id || u.name)) {
    return `guardian_chat_history_${u.email || u.id || u.name}`;
  }
  return 'guardian_chat_history_guest';
};

const getActiveSessionKey = (u) => {
  if (u && (u.email || u.id || u.name)) {
    return `guardian_active_session_${u.email || u.id || u.name}`;
  }
  return 'guardian_active_session_guest';
};

export const cleanBotMessageForDisplay = (text) => {
  if (!text || typeof text !== 'string') return '';
  let cleaned = text;

  // 1. Remove all emojis and decorative symbols (including variation selectors and joiners)
  cleaned = cleaned.replace(/[\u{1F300}-\u{1F9FF}\u{2600}-\u{27BF}\u{2300}-\u{23FF}\u{1FA00}-\u{1FAFF}\u{FE00}-\u{FE0F}\u{1F1E0}-\u{1F1FF}\u200D\u200E\u200F\u00A0]/gu, ' ');
  cleaned = cleaned.replace(/[📋⚖️⚖💡🛡️🛡📌🔴🟡🟢🏛️🏛📜⚠️🚨👮🧑‍⚖️👨‍⚖️👩‍⚖️🇮🇳📝🔍📊🎯⏳🔒🏷️🏷✨⭐💼🛑📖🔹🔸🔷🔶🔺🔻⬛⬜🔲🔳🔘▫️▪️◾◽§★☆✓✔✕✖]/g, '');

  // 2. Normalize Unicode bullet characters • ● ▪ ‣ into standard Markdown lists
  cleaned = cleaned.replace(/^[ \t]*[•●▪▫‣][ \t]*/gm, '- ');
  cleaned = cleaned.replace(/([^\n])[ \t]*[•●▪▫‣][ \t]*/g, '$1\n- ');

  // 3. Fix markdown headings with leftover spaces
  cleaned = cleaned.replace(/^(#{1,6})[ \t]+/gm, '$1 ');

  // 4. Ensure tables have blank lines around them without breaking rows inside tables
  cleaned = cleaned.replace(/([^\n|])\n(\|[^\n]+\|)/g, '$1\n\n$2');
  cleaned = cleaned.replace(/(\|[^\n]+\|)\n([^\n|])/g, '$1\n\n$2');
  cleaned = cleaned.replace(/(\|[^\n]+\|)\n\s*\n(\|[^\n]+\|)/g, '$1\n$2');

  // 5. Strip SECTION 9: CONFIDENCE AND VERIFICATION and trailing Disclaimer blocks
  cleaned = cleaned.replace(/\n*#{1,6}\s*SECTION\s*9\s*:?\s*CONFIDENCE\s+AND\s+VERIFICATION[\s\S]*?(?=\n#{1,6}\s+|\n---|\n\*?Disclaimer:|$)/gi, '');
  cleaned = cleaned.replace(/\n*(?:---\s*\n+)?\*?\s*Disclaimer\s*:[\s\S]*$/gi, '');
  cleaned = cleaned.replace(/\n+---\s*$/g, '');

  // 6. Clean multiple spaces and multi-blank lines exceeding 2
  cleaned = cleaned.replace(/[ \t]+/g, ' ');
  cleaned = cleaned.replace(/\n{3,}/g, '\n\n');
  return cleaned.trim();
};

const DEFAULT_SESSIONS = [
  {
    id: 'session_1',
    title: 'Consumer Protection Rights',
    date: 'Today',
    messages: [
      INITIAL_GREETING,
      { id: 2, sender: 'user', text: 'What are my basic rights as a consumer under the Consumer Protection Act 2019?' },
      { id: 3, sender: 'bot', text: '### Scenario Analysis\nUnder the Consumer Protection Act, 2019, consumers in India have statutory rights against defective goods, deficient services, and unfair trade practices.\n\n### Statutory Framework\n| Act & Section | Subject Matter | Forum / Authority |\n| :--- | :--- | :--- |\n| Consumer Protection Act, 2019 - Section 2(9) | Consumer Rights & Safety Standards | Central Consumer Protection Authority (CCPA) |\n| Consumer Protection Act, 2019 - Section 35 | Redressal Complaint Filing | District Consumer Disputes Redressal Commission (DCDRC) |\n\n### Legal Solution & Available Remedies\n- **National Consumer Helpline (1915):** Direct grievance registration and resolution.\n- **E-Daakhil Online Filing (edaakhil.nic.in):** Online formal complaint submission.\n\n### Step-by-Step Actionable Legal Steps\n- **Step 1:** Preserve purchase bills, delivery receipts, warranty cards, and communication logs.\n- **Step 2:** File a complaint on 1915 or edaakhil.nic.in.' }
    ]
  },
  {
    id: 'session_2',
    title: 'Property Boundary Dispute Notice',
    date: 'Yesterday',
    messages: [
      INITIAL_GREETING,
      { id: 2, sender: 'user', text: 'My neighbor is attempting to encroach on my land boundary. What should I do?' },
      { id: 3, sender: 'bot', text: '### Scenario Analysis\nUnlawful construction or boundary encroachment over private land without title or municipal permission.\n\n### Statutory Framework\n| Act & Section | Offence / Remedy | Forum / Authority |\n| :--- | :--- | :--- |\n| Bharatiya Nyaya Sanhita, 2023 - Section 329 | Criminal Trespass | Jurisdictional Magistrate / Police Station |\n| Specific Relief Act, 1963 - Section 38 | Permanent Injunction | Civil Court (Junior/Senior Division) |\n\n### Legal Solution & Available Remedies\n- **Civil Suit for Temporary Injunction under CPC Order 39 Rules 1 & 2**\n- **Police Complaint for Criminal Trespass**\n\n### Step-by-Step Actionable Legal Steps\n- **Step 1:** Collect Patta, Sale Deed, and revenue land survey maps.\n- **Step 2:** Issue a legal notice through an advocate.\n- **Step 3:** File an injunction suit in the Civil Court.' }
    ]
  }
];

const AIChatPage = () => {
  const navigate = useNavigate();
  const user = getStoredUser();

  // Settings State
  const [settings, setSettings] = useState(() => {
    const saved = localStorage.getItem('guardianSettings');
    return saved ? JSON.parse(saved) : {
      theme: 'light',
      speed: 'Detailed',
      apiKey: '',
      showDisclaimer: false
    };
  });

  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [tempSettings, setTempSettings] = useState(settings);
  const [searchQuery, setSearchQuery] = useState('');

  // History State initialized from localStorage
  const [history, setHistory] = useState(() => {
    const currentUser = getStoredUser();
    const key = getUserStorageKey(currentUser);
    const saved = localStorage.getItem(key);
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      } catch (e) {
        console.warn('Failed to parse chat history', e);
      }
    }
    return DEFAULT_SESSIONS;
  });

  // Active Session State
  const [currentSessionId, setCurrentSessionId] = useState(() => {
    const currentUser = getStoredUser();
    const activeKey = getActiveSessionKey(currentUser);
    const savedActive = localStorage.getItem(activeKey);
    return savedActive || (DEFAULT_SESSIONS[0] ? DEFAULT_SESSIONS[0].id : 'session_init');
  });

  // Messages State initialized from active session
  const [messages, setMessages] = useState(() => {
    const currentUser = getStoredUser();
    const key = getUserStorageKey(currentUser);
    const activeKey = getActiveSessionKey(currentUser);
    const savedHistory = localStorage.getItem(key);
    const savedActive = localStorage.getItem(activeKey);

    if (savedHistory) {
      try {
        const parsed = JSON.parse(savedHistory);
        if (Array.isArray(parsed) && parsed.length > 0) {
          const active = parsed.find(item => item.id === savedActive) || parsed[0];
          if (active && active.messages && active.messages.length > 0) {
            return active.messages;
          }
        }
      } catch (e) {}
    }
    return DEFAULT_SESSIONS[0] ? DEFAULT_SESSIONS[0].messages : [INITIAL_GREETING];
  });

  const [inputText, setInputText] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [hoveredHistoryId, setHoveredHistoryId] = useState(null);

  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  // Sync history to localStorage
  useEffect(() => {
    const currentUser = getStoredUser();
    const key = getUserStorageKey(currentUser);
    localStorage.setItem(key, JSON.stringify(history));
  }, [history]);

  // Sync active session ID to localStorage
  useEffect(() => {
    const currentUser = getStoredUser();
    const activeKey = getActiveSessionKey(currentUser);
    localStorage.setItem(activeKey, currentSessionId);
  }, [currentSessionId]);

  // When user logs in/changes or mounts, reload that user's chat history
  useEffect(() => {
    const currentUser = getStoredUser();
    const key = getUserStorageKey(currentUser);
    const activeKey = getActiveSessionKey(currentUser);
    const savedHistory = localStorage.getItem(key);
    const savedActive = localStorage.getItem(activeKey);

    if (savedHistory) {
      try {
        const parsed = JSON.parse(savedHistory);
        if (Array.isArray(parsed) && parsed.length > 0) {
          setHistory(parsed);
          const active = parsed.find(item => item.id === savedActive) || parsed[0];
          setCurrentSessionId(active.id);
          if (active.messages && active.messages.length > 0) {
            setMessages(active.messages);
          }
        }
      } catch (e) {}
    }
  }, [user?.email, user?.id]);

  // Apply theme
  useEffect(() => {
    document.body.setAttribute('data-theme', settings.theme);
  }, [settings.theme]);

  // Scroll to bottom on message update
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  // Auto resize textarea
  const handleInputChange = (e) => {
    setInputText(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 150)}px`;
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleSendMessage = async () => {
    const text = inputText.trim();
    if (!text || isThinking) return;

    // Add user message
    const userMsg = { id: Date.now(), sender: 'user', text };
    const updatedMessages = [...messages, userMsg];
    setMessages(updatedMessages);
    setInputText('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
    setIsThinking(true);

    try {
      const formattedHistory = updatedMessages
        .filter(m => (m.sender === 'user' || m.sender === 'bot') && m.text)
        .map(m => ({
          role: m.sender === 'user' ? 'user' : 'assistant',
          content: m.text
        }));

      const data = await chatService.sendMessage(text, settings.speed, settings.apiKey, formattedHistory);
      const rawReply = data.response || data.reply || "I am currently unable to process your request. Please try again.";
      const botMsg = {
        id: Date.now() + 1,
        sender: 'bot',
        text: cleanBotMessageForDisplay(rawReply)
      };
      const finalMessages = [...updatedMessages, botMsg];
      setMessages(finalMessages);

      // Update history
      setHistory(prev => {
        const sessionTitle = text.slice(0, 36) + (text.length > 36 ? '...' : '');
        const existingIdx = prev.findIndex(item => item.id === currentSessionId);

        if (existingIdx !== -1) {
          const isGenericTitle = prev[existingIdx].title === 'New Chat' || prev[existingIdx].title === 'General Legal Guidance' || prev[existingIdx].messages?.length <= 2;
          const updatedItem = {
            ...prev[existingIdx],
            messages: finalMessages,
            date: 'Just now',
            title: isGenericTitle ? sessionTitle : prev[existingIdx].title
          };
          const newHistory = [...prev];
          newHistory.splice(existingIdx, 1);
          return [updatedItem, ...newHistory];
        } else {
          const newSession = {
            id: currentSessionId,
            title: sessionTitle,
            date: 'Just now',
            messages: finalMessages
          };
          return [newSession, ...prev];
        }
      });
    } catch (err) {
      const errMsg = {
        id: Date.now() + 1,
        sender: 'bot',
        text: 'Sorry, I encountered an error. Please check your network connection and try again.'
      };
      const finalMessages = [...updatedMessages, errMsg];
      setMessages(finalMessages);
    } finally {
      setIsThinking(false);
    }
  };

  const handleNewChat = () => {
    const newId = 'session_' + Date.now();
    const initialMsgs = [INITIAL_GREETING];
    const newSession = {
      id: newId,
      title: 'New Chat',
      date: 'Just now',
      messages: initialMsgs
    };
    setCurrentSessionId(newId);
    setMessages(initialMsgs);
    setHistory(prev => [newSession, ...prev]);
  };

  const handleSelectHistoryItem = (item) => {
    setCurrentSessionId(item.id);
    if (item.messages && item.messages.length > 0) {
      setMessages(item.messages);
    } else {
      setMessages([INITIAL_GREETING]);
    }
  };

  const handleDeleteHistoryItem = (e, id) => {
    e.stopPropagation();
    setHistory(prev => {
      const updated = prev.filter(item => item.id !== id);
      if (id === currentSessionId) {
        if (updated.length > 0) {
          setCurrentSessionId(updated[0].id);
          setMessages(updated[0].messages || [INITIAL_GREETING]);
        } else {
          const freshId = 'session_' + Date.now();
          const freshSession = {
            id: freshId,
            title: 'General Legal Guidance',
            date: 'Today',
            messages: [INITIAL_GREETING]
          };
          setCurrentSessionId(freshId);
          setMessages([INITIAL_GREETING]);
          return [freshSession];
        }
      }
      return updated;
    });
  };

  const handleClearHistory = async () => {
    if (window.confirm('Clear all chat history for your account?')) {
      await chatService.clearHistory();
      const freshId = 'session_' + Date.now();
      const freshSession = {
        id: freshId,
        title: 'General Legal Guidance',
        date: 'Today',
        messages: [INITIAL_GREETING]
      };
      setCurrentSessionId(freshId);
      setMessages([INITIAL_GREETING]);
      setHistory([freshSession]);
    }
  };

  const handleSaveSettings = () => {
    setSettings(tempSettings);
    localStorage.setItem('guardianSettings', JSON.stringify(tempSettings));
    setIsSettingsOpen(false);
  };

  return (
    <div style={{
      height: '100vh',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
      backgroundColor: '#fbfbfb'
    }}>
      {/* Top Navbar */}
      <Navbar />

      {/* Main App Container */}
      <div style={{
        flex: 1,
        display: 'flex',
        height: 'calc(100vh - 54px)',
        overflow: 'hidden',
        position: 'relative'
      }}>
        {/* Sidebar */}
        <aside style={{
          width: '280px',
          backgroundColor: '#ffffff',
          borderRight: '1px solid rgba(199, 131, 52, 0.25)',
          display: 'flex',
          flexDirection: 'column',
          padding: '16px 14px',
          boxShadow: '2px 0 10px rgba(0, 0, 0, 0.03)',
          zIndex: 10
        }}>
          {/* Action Buttons */}
          <button
            onClick={handleNewChat}
            style={{
              width: '100%',
              padding: '10px 14px',
              backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
              color: 'white',
              border: 'none',
              borderRadius: '20px',
              cursor: 'pointer',
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '14px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              boxShadow: '0 2px 6px rgba(0,0,0,0.25)',
              marginBottom: '14px',
              transition: 'all 0.2s'
            }}
            onMouseEnter={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)'}
            onMouseLeave={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)'}
          >
            <i className="fas fa-plus"></i> New Chat
          </button>

          {/* Search Box */}
          <div style={{
            position: 'relative',
            marginBottom: '14px'
          }}>
            <i
              className="fas fa-search"
              style={{
                position: 'absolute',
                left: '12px',
                top: '50%',
                transform: 'translateY(-50%)',
                color: '#999',
                fontSize: '12px'
              }}
            ></i>
            <input
              type="text"
              placeholder="Search chat..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                width: '100%',
                padding: '7px 10px 7px 32px',
                border: '1px solid #ddd',
                borderRadius: '16px',
                outline: 'none',
                fontFamily: '"home-cred", serif',
                fontSize: '13px',
                boxSizing: 'border-box',
                transition: 'border-color 0.2s'
              }}
              onFocus={(e) => e.target.style.borderColor = '#c78334'}
              onBlur={(e) => e.target.style.borderColor = '#ddd'}
            />
          </div>

          {/* Chat History List */}
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            <h3 style={{
              fontFamily: '"home-font", Cinzel, serif',
              fontSize: '12px',
              color: '#8f6703',
              textTransform: 'uppercase',
              margin: '0 0 8px 4px',
              letterSpacing: '0.5px'
            }}>
              <i className="fas fa-history"></i> Chat History
            </h3>

            <ul style={{
              listStyle: 'none',
              padding: 0,
              margin: 0,
              flex: 1,
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '4px'
            }}>
              {history
                .filter(h => (h.title || '').toLowerCase().includes(searchQuery.toLowerCase()))
                .map(item => {
                  const isHovered = hoveredHistoryId === item.id;
                  const isActive = item.id === currentSessionId;
                  return (
                    <li
                      key={item.id}
                      onMouseEnter={() => setHoveredHistoryId(item.id)}
                      onMouseLeave={() => setHoveredHistoryId(null)}
                      onClick={() => handleSelectHistoryItem(item)}
                      style={{
                        padding: '9px 10px',
                        borderRadius: '8px',
                        cursor: 'pointer',
                        color: isActive ? '#966125' : (isHovered ? '#966125' : '#444'),
                        backgroundColor: isActive ? 'rgba(199, 131, 52, 0.16)' : (isHovered ? 'rgba(199, 131, 52, 0.08)' : 'transparent'),
                        borderLeft: isActive ? '3px solid #966125' : '3px solid transparent',
                        fontFamily: '"home-cred", serif',
                        fontSize: '13px',
                        fontWeight: isActive ? 600 : 400,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: '8px',
                        transition: 'all 0.18s'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden', flex: 1 }}>
                        <i className="fas fa-comment-alt" style={{ color: isActive ? '#966125' : '#c78334', fontSize: '11px', flexShrink: 0 }}></i>
                        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {item.title}
                        </span>
                      </div>

                      {isHovered && (
                        <button
                          onClick={(e) => handleDeleteHistoryItem(e, item.id)}
                          title="Delete this chat from history"
                          style={{
                            background: 'none',
                            border: 'none',
                            color: '#b71c1c',
                            cursor: 'pointer',
                            padding: '2px 4px',
                            borderRadius: '4px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: '12px',
                            flexShrink: 0,
                            transition: 'transform 0.15s'
                          }}
                          onMouseEnter={(e) => e.currentTarget.style.transform = 'scale(1.18)'}
                          onMouseLeave={(e) => e.currentTarget.style.transform = 'scale(1)'}
                        >
                          <i className="fas fa-trash-alt"></i>
                        </button>
                      )}
                    </li>
                  );
                })}
            </ul>

            <button
              onClick={handleClearHistory}
              style={{
                marginTop: '8px',
                padding: '6px',
                fontSize: '11px',
                color: '#888',
                backgroundColor: 'transparent',
                border: 'none',
                cursor: 'pointer',
                fontFamily: '"home-cred", serif',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '5px'
              }}
              onMouseEnter={(e) => e.currentTarget.style.color = '#d32f2f'}
              onMouseLeave={(e) => e.currentTarget.style.color = '#888'}
            >
              <i className="fas fa-trash"></i> Clear History
            </button>
          </div>

          {/* User Profile Card at Bottom */}
          <div style={{
            marginTop: 'auto',
            paddingTop: '12px',
            borderTop: '1px solid #eee',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '8px',
            position: 'relative'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden' }}>
              <div style={{
                width: '32px',
                height: '32px',
                backgroundColor: '#966125',
                color: 'white',
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontFamily: '"title", Cinzel, serif',
                fontWeight: 'bold',
                fontSize: '12px',
                flexShrink: 0
              }}>
                {user?.name ? user.name.charAt(0).toUpperCase() : 'V'}
              </div>
              <div style={{ overflow: 'hidden' }}>
                <h4 style={{
                  fontFamily: '"title", Cinzel, serif',
                  fontSize: '13px',
                  margin: 0,
                  color: '#333',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap'
                }}>
                  {user?.name || 'Vishnu Somu'}
                </h4>
                <span style={{ fontFamily: '"home-cred", serif', fontSize: '11px', color: '#888' }}>
                  {user?.role || 'User'} • <span style={{ color: '#2e7d32' }}>Active</span>
                </span>
              </div>
            </div>

            <i
              className="fas fa-cog"
              onClick={() => {
                setTempSettings(settings);
                setIsSettingsOpen(true);
              }}
              title="Settings"
              style={{
                color: '#966125',
                cursor: 'pointer',
                padding: '6px',
                fontSize: '14px'
              }}
            ></i>
          </div>
        </aside>

        {/* Main Chat Conversation Area */}
        <main style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          backgroundColor: '#faf8f5',
          height: '100%',
          position: 'relative',
          overflow: 'hidden'
        }}>
          {/* Message Stream */}
          <div style={{
            flex: 1,
            overflowY: 'auto',
            padding: '24px 32px 110px 32px',
            display: 'flex',
            flexDirection: 'column',
            gap: '18px',
            maxWidth: '1320px',
            margin: '0 auto',
            width: '100%',
            boxSizing: 'border-box'
          }}>
            {(Array.isArray(messages) ? messages : [INITIAL_GREETING]).map((msg, idx) => {
              if (!msg) return null;
              const isUser = msg.sender === 'user' || msg.sender === 'me';
              const rawText = typeof msg.text === 'string' ? msg.text : (typeof msg.content === 'string' ? msg.content : String(msg.text || ''));
              const textContent = isUser ? rawText : cleanBotMessageForDisplay(rawText);
              const isDetailed = !isUser && (textContent.includes('###') || textContent.includes('|') || textContent.length > 280);

              return (
                <div
                  key={msg.id || idx}
                  style={{
                    display: 'flex',
                    flexDirection: isUser ? 'row-reverse' : 'row',
                    gap: '12px',
                    alignItems: 'flex-start',
                    position: 'relative',
                    width: '100%'
                  }}
                >
                  <div style={{
                    width: '38px',
                    height: '38px',
                    borderRadius: '50%',
                    overflow: 'hidden',
                    flexShrink: 0,
                    boxShadow: '0 1px 5px rgba(0,0,0,0.12)',
                    border: '1.5px solid #966125',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    backgroundColor: isUser ? '#966125' : '#ffffff',
                    marginTop: '2px'
                  }}>
                    {isUser ? (
                      <span style={{ color: 'white', fontFamily: '"title", Cinzel, serif', fontSize: '14px', fontWeight: 'bold' }}>
                        {user?.name ? user.name.charAt(0).toUpperCase() : 'V'}
                      </span>
                    ) : (
                      <img src="/Guardian.png" alt="Bot" style={{ width: '100%', height: '100%', objectFit: 'contain', backgroundColor: '#ffffff', padding: '2px' }} />
                    )}
                  </div>

                  <div style={{
                    position: 'relative',
                    maxWidth: isUser ? '75%' : (isDetailed ? '96%' : '80%'),
                    width: isUser ? 'fit-content' : (isDetailed ? '100%' : 'fit-content'),
                    flex: isDetailed ? '1' : '0 1 auto'
                  }}>
                    <div style={{
                      padding: isUser ? '12px 18px' : (isDetailed ? '20px 26px' : '14px 20px'),
                      borderRadius: isUser ? '20px 20px 4px 20px' : '16px 20px 20px 4px',
                      backgroundImage: isUser
                        ? 'linear-gradient(to bottom right, #c78334, #7c5a04)'
                        : 'linear-gradient(to bottom right, #ffffff, #fcfaf7)',
                      color: isUser ? '#ffffff' : '#222222',
                      fontFamily: '"home-cred", Georgia, serif',
                      fontSize: '14.5px',
                      lineHeight: '1.65',
                      boxShadow: '0 2px 8px rgba(0,0,0,0.05)',
                      border: isUser ? 'none' : '1px solid rgba(199, 131, 52, 0.25)',
                      textAlign: 'left',
                      wordBreak: 'break-word',
                      boxSizing: 'border-box'
                    }}>
                      {isUser ? (
                        <div style={{ whiteSpace: 'pre-wrap', fontSize: '14.5px' }}>{textContent}</div>
                      ) : (
                        <div className="guardian-markdown-content" style={{ color: '#2b2b2b' }}>
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                              h3: ({ node, ...props }) => (
                                <div style={{
                                  marginTop: '18px',
                                  marginBottom: '10px',
                                  padding: '8px 14px',
                                  backgroundColor: 'rgba(199, 131, 52, 0.08)',
                                  borderLeft: '4px solid #966125',
                                  borderRadius: '0 8px 8px 0',
                                  fontFamily: '"title", Cinzel, serif',
                                  fontSize: '15.5px',
                                  fontWeight: 700,
                                  color: '#6e4514',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '8px'
                                }}>
                                  <span {...props} />
                                </div>
                              ),
                              h4: ({ node, ...props }) => (
                                <div style={{
                                  marginTop: '14px',
                                  marginBottom: '8px',
                                  fontFamily: '"home-para", Cinzel, serif',
                                  fontSize: '14px',
                                  fontWeight: 600,
                                  color: '#8f6703'
                                }} {...props} />
                              ),
                              p: ({ node, ...props }) => (
                                <p style={{
                                  margin: '8px 0',
                                  lineHeight: '1.68',
                                  fontSize: '14.5px',
                                  color: '#2b2b2b'
                                }} {...props} />
                              ),
                              strong: ({ node, ...props }) => (
                                <strong style={{ color: '#5a3809', fontWeight: 600 }} {...props} />
                              ),
                              ul: ({ node, ...props }) => (
                                <ul style={{
                                  margin: '8px 0',
                                  paddingLeft: '22px',
                                  listStyleType: 'disc'
                                }} {...props} />
                              ),
                              ol: ({ node, ...props }) => (
                                <ol style={{
                                  margin: '8px 0',
                                  paddingLeft: '22px'
                                }} {...props} />
                              ),
                              li: ({ node, ...props }) => (
                                <li style={{
                                  margin: '6px 0',
                                  lineHeight: '1.62',
                                  fontSize: '14.5px',
                                  color: '#2b2b2b'
                                }} {...props} />
                              ),
                              table: ({ node, ...props }) => (
                                <div style={{
                                  overflowX: 'auto',
                                  margin: '14px 0',
                                  borderRadius: '10px',
                                  border: '1px solid rgba(199, 131, 52, 0.28)',
                                  boxShadow: '0 2px 8px rgba(0, 0, 0, 0.04)',
                                  backgroundColor: '#ffffff'
                                }}>
                                  <table style={{
                                    width: '100%',
                                    borderCollapse: 'collapse',
                                    fontSize: '13.5px',
                                    textAlign: 'left'
                                  }} {...props} />
                                </div>
                              ),
                              thead: ({ node, ...props }) => (
                                <thead style={{
                                  backgroundColor: '#f5ede0',
                                  color: '#5a3809',
                                  fontFamily: '"title", Cinzel, serif',
                                  fontWeight: 700,
                                  borderBottom: '2px solid rgba(199, 131, 52, 0.35)'
                                }} {...props} />
                              ),
                              tbody: ({ node, ...props }) => (
                                <tbody {...props} />
                              ),
                              tr: ({ node, isHeader, ...props }) => (
                                <tr style={{
                                  borderBottom: '1px solid rgba(199, 131, 52, 0.12)',
                                  transition: 'background-color 0.15s ease'
                                }}
                                onMouseEnter={(e) => e.currentTarget.style.backgroundColor = 'rgba(199, 131, 52, 0.05)'}
                                onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                                {...props} />
                              ),
                              th: ({ node, ...props }) => (
                                <th style={{
                                  padding: '11px 14px',
                                  fontWeight: 600,
                                  fontSize: '13px',
                                  color: '#5a3809',
                                  borderRight: '1px solid rgba(199, 131, 52, 0.2)'
                                }} {...props} />
                              ),
                              td: ({ node, ...props }) => (
                                <td style={{
                                  padding: '11px 14px',
                                  fontSize: '13.5px',
                                  color: '#2d2d2d',
                                  borderRight: '1px solid rgba(199, 131, 52, 0.12)',
                                  verticalAlign: 'top',
                                  lineHeight: '1.58'
                                }} {...props} />
                              ),
                              hr: () => (
                                <hr style={{
                                  margin: '18px 0',
                                  border: 'none',
                                  borderTop: '1px solid rgba(199, 131, 52, 0.25)'
                                }} />
                              ),
                              blockquote: ({ node, ...props }) => (
                                <blockquote style={{
                                  margin: '10px 0',
                                  padding: '10px 16px',
                                  borderLeft: '4px solid #c78334',
                                  backgroundColor: 'rgba(199, 131, 52, 0.07)',
                                  fontStyle: 'italic',
                                  color: '#444',
                                  borderRadius: '0 8px 8px 0'
                                }} {...props} />
                              )
                            }}
                          >
                            {textContent}
                          </ReactMarkdown>
                        </div>
                      )}
                      {!isUser && (
                        <div style={{
                          marginTop: '10px',
                          paddingTop: '6px',
                          borderTop: '1px dashed rgba(199, 131, 52, 0.18)',
                          fontSize: '10.5px',
                          color: '#888',
                          fontStyle: 'italic'
                        }}>
                          Disclaimer: For general Indian law awareness only — please consult a qualified advocate for case-specific advice.
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}

            {isThinking && (
              <div style={{ display: 'flex', gap: '14px', alignItems: 'center' }}>
                <div style={{
                  width: '38px',
                  height: '38px',
                  borderRadius: '50%',
                  overflow: 'hidden',
                  flexShrink: 0,
                  border: '2px solid #966125'
                }}>
                  <img src="/Guardian.png" alt="Bot" style={{ width: '100%', height: '100%', objectFit: 'contain', backgroundColor: '#ffffff', padding: '2px' }} />
                </div>
                <div style={{
                  padding: '12px 22px',
                  borderRadius: '20px',
                  backgroundColor: 'white',
                  border: '1px solid rgba(199, 131, 52, 0.25)',
                  fontFamily: '"home-cred", serif',
                  fontSize: '13.5px',
                  color: '#966125',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.04)'
                }}>
                  <i className="fas fa-spinner fa-spin"></i> Analyzing Indian Legal Provisions & Applicable Law...
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Bottom Chat Input Bar */}
          <div style={{
            position: 'absolute',
            bottom: 0,
            left: 0,
            width: '100%',
            backgroundColor: '#ffffff',
            padding: '12px 30px 16px 30px',
            boxShadow: '0 -2px 10px rgba(0,0,0,0.06)',
            boxSizing: 'border-box',
            zIndex: 10
          }}>
            <div style={{
              maxWidth: '1280px',
              margin: '0 auto',
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              backgroundColor: '#ffffff',
              border: '1.5px solid #c78334',
              borderRadius: '25px',
              padding: '6px 16px',
              boxShadow: '0 2px 6px rgba(0,0,0,0.04)'
            }}>
              <button
                onClick={() => alert('Document analysis feature: Attach legal drafts or petitions for clause review.')}
                title="Attach Document"
                style={{
                  background: 'none',
                  border: 'none',
                  color: '#966125',
                  fontSize: '16px',
                  cursor: 'pointer',
                  padding: '4px 6px'
                }}
              >
                <i className="fas fa-plus"></i>
              </button>

              <textarea
                ref={textareaRef}
                value={inputText}
                onChange={handleInputChange}
                onKeyDown={handleKeyDown}
                placeholder="Ask any Indian legal question or describe a scenario..."
                rows={1}
                style={{
                  flex: 1,
                  border: 'none',
                  outline: 'none',
                  resize: 'none',
                  fontFamily: '"home-cred", Georgia, serif',
                  fontSize: '14.5px',
                  color: '#333',
                  padding: '6px 4px',
                  background: 'transparent',
                  lineHeight: '1.4'
                }}
              />

              <button
                onClick={handleSendMessage}
                title="Send Message"
                style={{
                  height: '38px',
                  width: '38px',
                  borderRadius: '50%',
                  border: 'none',
                  backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                  color: 'white',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '13px',
                  transition: 'all 0.2s',
                  flexShrink: 0
                }}
                onMouseEnter={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)'}
                onMouseLeave={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)'}
              >
                <i className="fas fa-paper-plane"></i>
              </button>
            </div>
            <p style={{
              textAlign: 'center',
              fontFamily: '"home-cred", serif',
              fontSize: '10.5px',
              color: '#888',
              margin: '6px 0 0 0'
            }}>
              Disclaimer: Guardian AI provides educational Indian law information only, not formal legal advice. Please verify critical filings with a qualified advocate.
            </p>
          </div>
        </main>
      </div>

      {/* Settings Modal */}
      {isSettingsOpen && (
        <div className="modal" onClick={() => setIsSettingsOpen(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ borderRadius: '20px', fontFamily: '"home-cred", serif' }}>
            <span className="close-btn" onClick={() => setIsSettingsOpen(false)}>&times;</span>
            <h2 style={{ fontFamily: '"title", Cinzel, serif', color: '#966125', marginBottom: '20px', fontSize: '20px' }}>
              <i className="fas fa-cog"></i> Chatbot Settings
            </h2>

            <div className="setting-group">
              <label style={{ fontFamily: '"home-para", Cinzel, serif', fontSize: '13px', color: '#444' }}>Response Speed</label>
              <div className="toggle-options" style={{ borderRadius: '15px', overflow: 'hidden' }}>
                <button
                  className={`toggle-btn ${tempSettings.speed === 'Detailed' ? 'active' : ''}`}
                  onClick={() => setTempSettings(prev => ({ ...prev, speed: 'Detailed' }))}
                  style={{ fontFamily: '"home-cred", serif', fontSize: '13px' }}
                >
                  Detailed (Local)
                </button>
                <button
                  className={`toggle-btn ${tempSettings.speed === 'Fast' ? 'active' : ''}`}
                  onClick={() => setTempSettings(prev => ({ ...prev, speed: 'Fast' }))}
                  style={{ fontFamily: '"home-cred", serif', fontSize: '13px' }}
                >
                  Fast (Gemini)
                </button>
              </div>
            </div>

            {tempSettings.speed === 'Fast' && (
              <div className="setting-group">
                <label style={{ fontFamily: '"home-para", Cinzel, serif', fontSize: '13px', color: '#444' }}>Google API Key (for Fast Mode)</label>
                <input
                  type="password"
                  placeholder="Enter Gemini API Key"
                  value={tempSettings.apiKey}
                  onChange={(e) => setTempSettings(prev => ({ ...prev, apiKey: e.target.value }))}
                  style={{ borderRadius: '10px' }}
                />
              </div>
            )}

            <div className="modal-footer" style={{ marginTop: '20px' }}>
              <button
                className="save-btn"
                onClick={handleSaveSettings}
                style={{
                  backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                  fontFamily: '"home-para", Cinzel, serif',
                  borderRadius: '20px',
                  padding: '10px'
                }}
              >
                Save Preferences
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AIChatPage;
