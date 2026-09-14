import React, { useState, useRef, useEffect, useMemo } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import {
  directMessageService,
  getStoredUser,
  setStoredUser,
  authService,
  formatProperName,
  getCanonicalEntityId,
  makeDeterministicConvKey
} from '../services/api';

const CANONICAL_ADVOCATES = [
  {
    peer_id: 'advocate_udhayakumar',
    peer_name: 'Adv. Udhayakumar',
    peer_role: 'Advocate',
    peer_avatar: '/download.jpg',
    last_message: 'I have reviewed your district court matter. Please share the agreement copies.'
  },
  {
    peer_id: 'advocate_vishnu_prasaath',
    peer_name: 'Adv. Vishnu prasaath S',
    peer_role: 'Advocate',
    peer_avatar: '/download.jpg',
    last_message: 'We can draft the cyber complaint and file the restitution petition promptly.'
  },
  {
    peer_id: 'advocate_sriraam',
    peer_name: 'Adv. Sriraam',
    peer_role: 'Advocate',
    peer_avatar: '/download.jpg',
    last_message: 'Consumer court petitions have a straightforward summary procedure under Section 35.'
  },
  {
    peer_id: 'advocate_sethumadhavan',
    peer_name: 'Adv. Sethumadhavan',
    peer_role: 'Advocate',
    peer_avatar: '/download.jpg',
    last_message: 'Please send over the relevant title deeds and mutation records for verification.'
  }
];

export const getCanonicalAdvocateName = (rawName) => {
  if (!rawName) return null;
  const lower = String(rawName).toLowerCase().replace(/^adv\.\s*/i, '').replace(/^advocate\s*/i, '').trim();

  if (lower.includes('udhay')) return "Adv. Udhayakumar";
  if (lower.includes('vishnu') || lower.includes('prasaath')) return "Adv. Vishnu prasaath S";
  if (lower.includes('sriraam') || lower.includes('sriram')) return "Adv. Sriraam";
  if (lower.includes('sethu')) return "Adv. Sethumadhavan";

  return null;
};

const UserChatPage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const user = getStoredUser();

  const userId = getCanonicalEntityId(user?.id || user?.email || user?.name || 'user_vishnu_prasaath', 'User');
  const userName = user?.name || (user?.email ? formatProperName(user.email) : 'Vishnu prasaath S');

  const defaultConversations = useMemo(() => {
    return CANONICAL_ADVOCATES.map((adv, idx) => ({
      id: 2000 + idx,
      conv_key: makeDeterministicConvKey(userId, adv.peer_id),
      peer_id: adv.peer_id,
      peer_name: adv.peer_name,
      peer_role: adv.peer_role,
      peer_avatar: adv.peer_avatar,
      last_message: adv.last_message,
      last_message_time: new Date().toISOString(),
      last_time: 'Recent',
      messages: []
    }));
  }, [userId]);

  const [conversations, setConversations] = useState(defaultConversations);
  const [activeConvKey, setActiveConvKey] = useState(
    location.state?.selectPeerName ? makeDeterministicConvKey(userId, getCanonicalEntityId(location.state.selectPeerId || location.state.selectPeerName, 'Advocate')) : null
  );
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const chatBottomRef = useRef(null);

  // Load conversations from backend
  useEffect(() => {
    const loadConversations = async () => {
      try {
        const backendConvs = await directMessageService.getConversations(userId, userName, 'User');
        let combined = [...defaultConversations];

        if (Array.isArray(backendConvs) && backendConvs.length > 0) {
          backendConvs.forEach(bConv => {
            const canonical = getCanonicalAdvocateName(bConv.peer_name || bConv.name || bConv.lawyer_name);
            if (!canonical) return;

            const idx = combined.findIndex(c =>
              c.conv_key === bConv.conv_key ||
              getCanonicalAdvocateName(c.peer_name) === canonical
            );
            const isCurrActive = bConv.conv_key === activeConvKey;
            const unreadCount = isCurrActive ? 0 : (bConv.unread_count || 0);

            if (idx !== -1) {
              combined[idx] = {
                ...combined[idx],
                ...bConv,
                peer_name: canonical,
                unread_count: unreadCount,
                last_message: bConv.last_message || combined[idx].last_message,
                last_message_time: bConv.last_message_time || combined[idx].last_message_time,
                last_time: bConv.last_message_time ? new Date(bConv.last_message_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : combined[idx].last_time
              };
            } else {
              combined.unshift({ ...bConv, peer_name: canonical, unread_count: unreadCount });
            }
          });
        }

        // Passed peer from navigate state
        const passedPeerId = location.state?.selectPeerId;
        const passedPeerName = location.state?.selectPeerName;
        const passedPeerRole = location.state?.selectPeerRole || 'Advocate';
        const passedPeerAvatar = location.state?.selectPeerAvatar || '/download.jpg';

        if (passedPeerName) {
          const canonicalPassed = getCanonicalAdvocateName(passedPeerName);
          if (canonicalPassed) {
            const canonicalPeerId = getCanonicalEntityId(passedPeerId || passedPeerName, 'Advocate');
            const targetKey = makeDeterministicConvKey(userId, canonicalPeerId);
            const match = combined.find(c => c.conv_key === targetKey || getCanonicalAdvocateName(c.peer_name) === canonicalPassed);

            if (match) {
              setActiveConvKey(match.conv_key);
            } else {
              const nowIso = new Date().toISOString();
              const newChannel = {
                id: Date.now(),
                conv_key: targetKey,
                peer_id: canonicalPeerId,
                peer_name: canonicalPassed,
                peer_role: passedPeerRole,
                peer_avatar: passedPeerAvatar,
                last_message: `Welcome! I am ${canonicalPassed}. How can I assist you?`,
                last_message_time: nowIso,
                last_time: 'Just now',
                unread_count: 0,
                messages: []
              };
              combined = [newChannel, ...combined];
              setActiveConvKey(targetKey);
            }
          }
        }

        setConversations(combined);
      } catch (err) {
        console.warn('Using default conversations', err);
      }
    };

    loadConversations();
  }, [userId, userName, defaultConversations, location.state]);

  // Load active messages and mark as read
  useEffect(() => {
    if (!activeConvKey) return;

    const fetchMessages = async () => {
      try {
        const msgs = await directMessageService.getMessages(activeConvKey, userId);
        if (Array.isArray(msgs)) {
          setMessages(msgs);
        }
        // Mark as read in backend
        await directMessageService.markAsRead(activeConvKey, userId);
      } catch (err) {
        // Fallback to local messages
      }
    };
    fetchMessages();
  }, [activeConvKey, userId]);

  // Live polling: updates latest messages and bumps freshest conversation to the top
  useEffect(() => {
    const pollTimer = setInterval(async () => {
      try {
        const backendConvs = await directMessageService.getConversations(userId, userName, 'User');
        if (Array.isArray(backendConvs) && backendConvs.length > 0) {
          setConversations(prev => {
            let updated = [...prev];
            let changed = false;
            backendConvs.forEach(bConv => {
              const canonical = getCanonicalAdvocateName(bConv.peer_name || bConv.name || bConv.lawyer_name);
              if (!canonical) return;

              const idx = updated.findIndex(c =>
                c.conv_key === bConv.conv_key ||
                getCanonicalAdvocateName(c.peer_name) === canonical
              );
              const isCurrActive = bConv.conv_key === activeConvKey;
              const unread = isCurrActive ? 0 : (bConv.unread_count || 0);

              if (idx !== -1) {
                if (
                  (bConv.last_message && bConv.last_message !== updated[idx].last_message) ||
                  updated[idx].unread_count !== unread
                ) {
                  updated[idx] = {
                    ...updated[idx],
                    ...bConv,
                    peer_name: canonical,
                    unread_count: unread,
                    last_message: bConv.last_message,
                    last_message_time: bConv.last_message_time || new Date().toISOString(),
                    last_time: new Date(bConv.last_message_time || Date.now()).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                  };
                  changed = true;
                }
              } else {
                updated.unshift({ ...bConv, peer_name: canonical, unread_count: unread });
                changed = true;
              }
            });
            return changed ? updated : prev;
          });
        }

        if (activeConvKey) {
          const liveMsgs = await directMessageService.getMessages(activeConvKey, userId);
          if (Array.isArray(liveMsgs)) {
            setMessages(prev => {
              if (liveMsgs.length !== prev.length || (liveMsgs.length > 0 && liveMsgs[liveMsgs.length - 1].id !== prev[prev.length - 1]?.id)) {
                return liveMsgs;
              }
              return prev;
            });
          }
        }
      } catch (e) {
        // ignore background poll errors
      }
    }, 2000);

    return () => clearInterval(pollTimer);
  }, [userId, userName, activeConvKey]);

  // Auto-scroll
  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const activeConv = conversations.find(c => c.conv_key === activeConvKey) || conversations[0];

  const handleSend = async () => {
    const text = inputText.trim();
    if (!text || !activeConv) return;

    const recipientId = activeConv.peer_id;
    const recipientName = activeConv.peer_name;
    const nowIso = new Date().toISOString();
    const currentTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    const newMsg = {
      id: Date.now(),
      conv_key: activeConvKey,
      sender_id: userId,
      sender_name: userName,
      sender_role: 'User',
      recipient_id: recipientId,
      recipient_name: recipientName,
      text: text,
      time: currentTime,
      created_at: nowIso
    };

    setMessages(prev => [...prev, newMsg]);
    setInputText('');

    // Bump to top immediately
    setConversations(prev => {
      const idx = prev.findIndex(c => c.conv_key === activeConvKey);
      if (idx !== -1) {
        const updated = {
          ...prev[idx],
          last_message: text,
          last_message_time: nowIso,
          last_time: currentTime
        };
        const nextList = [...prev];
        nextList.splice(idx, 1);
        return [updated, ...nextList];
      }
      return prev;
    });

    try {
      await directMessageService.sendMessage(
        activeConvKey,
        userId,
        userName,
        'User',
        recipientId,
        recipientName,
        text
      );
    } catch (e) {
      console.warn('Sync failed', e);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSelectConversation = (convKey) => {
    setActiveConvKey(convKey);
    setConversations(prev => prev.map(c => c.conv_key === convKey ? { ...c, unread_count: 0 } : c));
    directMessageService.markAsRead(convKey, userId);
  };

  const handleLogout = (e) => {
    e.preventDefault();
    authService.logout();
    navigate('/');
  };

  const totalUnreadCount = useMemo(() => {
    return conversations.reduce((acc, c) => acc + (c.unread_count || 0), 0);
  }, [conversations]);

  // Filter conversations with Search
  const filteredConversations = useMemo(() => {
    // Sort by latest message time
    const sorted = [...conversations].sort((a, b) => {
      const tA = new Date(a.last_message_time || 0).getTime();
      const tB = new Date(b.last_message_time || 0).getTime();
      return tB - tA;
    });

    if (!searchQuery.trim()) return sorted;
    const query = searchQuery.toLowerCase();
    return sorted.filter(c => {
      const name = (c.peer_name || '').toLowerCase();
      const lastMsg = (c.last_message || '').toLowerCase();
      return name.includes(query) || lastMsg.includes(query);
    });
  }, [conversations, searchQuery]);

  return (
    <div className="guardian-chat-body">
      {/* Header Bar */}
      <div className="guardian-chat-bar" id="bar">
        <div className="guardian-chat-title" id="title">
          <Link to="/home" style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <img
              src="/Guardian.png"
              alt="Logo"
              style={{ width: '34px', height: '34px', borderRadius: '50%', background: '#fff', padding: '2px', border: '1px solid #ffd180' }}
              onError={(e) => { e.target.style.display = 'none'; }}
            />
            <h1 id="guardian">Guardian</h1>
          </Link>
        </div>

        <div className="guardian-chat-options" id="options">
          <Link to="/profile/user">
            <h4>Profile</h4>
          </Link>
          <Link to="/advocates">
            <h4>Select Advocate</h4>
          </Link>
          <Link to="/chat">
            <h4>AI Assistant</h4>
          </Link>
          {totalUnreadCount > 0 && (
            <div style={{ display: 'flex', alignItems: 'center', background: 'rgba(37, 211, 102, 0.18)', border: '1px solid #25D366', borderRadius: '15px', padding: '4px 12px', gap: '5px' }}>
              <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#25D366', display: 'inline-block' }}></span>
              <span style={{ fontSize: '11px', color: '#25D366', fontWeight: 'bold' }}>{totalUnreadCount} New</span>
            </div>
          )}
          <a href="#logout" onClick={handleLogout}>
            <h4>Logout</h4>
          </a>
        </div>
      </div>

      {/* Main Split Page */}
      <div className="guardian-chat-page" id="page">
        {/* Left Column - Notifications / Contacts with WhatsApp Search */}
        <div className="guardian-chat-notify" id="notify">
          {/* WhatsApp-Style Search Bar */}
          <div className="guardian-chat-search-container">
            <div className="guardian-chat-search-input-wrapper">
              <svg
                className="guardian-chat-search-icon"
                style={{ width: '14px', height: '14px', fill: '#966125', position: 'absolute', left: '12px' }}
                viewBox="0 0 24 24"
              >
                <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z" />
              </svg>
              <input
                type="text"
                className="guardian-chat-search-input"
                placeholder="Search chats or messages..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  style={{
                    position: 'absolute',
                    right: '10px',
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    color: '#888',
                    fontSize: '12px',
                    padding: '0 4px'
                  }}
                >
                  ✕
                </button>
              )}
            </div>
          </div>

          {/* Virtual Assistant Card */}
          <div
            className="guardian-chat-person"
            id="person"
            onClick={() => navigate('/chat')}
            title="Click to talk with Guardian AI Assistant"
            style={{ borderBottom: '2px solid rgba(150, 97, 37, 0.2)' }}
          >
            <img className="guardian-chat-pfp" id="pfp" src="/download.jpg" alt="The Guardian" />
            <div className="guardian-chat-name-messages" id="name-messages">
              <div className="guardian-chat-top-row">
                <h3 className="guardian-chat-name" id="name">The Guardian</h3>
                <span className="guardian-chat-time">AI Guide</span>
              </div>
              <div className="guardian-chat-bottom-row">
                <p className="guardian-chat-message-preview" id="message">
                  + 24/7 AI Legal Assistant & IPC/BNS Advisor
                </p>
                <span className="guardian-chat-role-badge">Virtual Assistant</span>
              </div>
            </div>
          </div>

          {/* Filtered Advocate Contacts (Sorted with latest received message on top) */}
          {filteredConversations.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '30px 16px', color: '#666', fontFamily: 'home-cred, Georgia, serif', fontSize: '13px' }}>
              No chats found matching "{searchQuery}"
            </div>
          ) : (
            filteredConversations.map((val) => {
              const isSelected = val.conv_key === activeConvKey;
              const hasUnread = !isSelected && (val.unread_count > 0);

              // Derive the lastly received/sent message dynamically if currently active
              const lastMsgText = (isSelected && messages && messages.length > 0)
                ? (messages[messages.length - 1].text || messages[messages.length - 1].receiver || messages[messages.length - 1].sender || val.last_message)
                : (val.last_message || '+ New Messages');

              const lastMsgTime = (isSelected && messages && messages.length > 0)
                ? (messages[messages.length - 1].time || (messages[messages.length - 1].created_at ? new Date(messages[messages.length - 1].created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : val.last_time || 'Just now'))
                : (val.last_time || 'Recent');

              return (
                <div
                  key={val.conv_key || val.id}
                  className={`guardian-chat-person ${isSelected ? 'active' : ''}`}
                  id="person"
                  onClick={() => handleSelectConversation(val.conv_key)}
                >
                  <div style={{ position: 'relative', flexShrink: 0 }}>
                    <img
                      className="guardian-chat-pfp"
                      id="pfp"
                      src={val.peer_avatar || val.image || '/download.jpg'}
                      alt={val.peer_name || val.name}
                      onError={(e) => { e.target.src = '/download.jpg'; }}
                    />
                    {hasUnread && (
                      <span style={{
                        position: 'absolute',
                        bottom: '2px',
                        right: '2px',
                        width: '12px',
                        height: '12px',
                        background: '#25D366',
                        borderRadius: '50%',
                        border: '2px solid #ffffff',
                        boxShadow: '0 1px 3px rgba(0,0,0,0.3)'
                      }}></span>
                    )}
                  </div>
                  <div className="guardian-chat-name-messages" id="name-messages">
                    <div className="guardian-chat-top-row">
                      <h3 className="guardian-chat-name" id="name">{val.peer_name || val.name}</h3>
                      <span className={`guardian-chat-time ${hasUnread ? 'unread' : ''}`}>{lastMsgTime}</span>
                    </div>
                    <div className="guardian-chat-bottom-row">
                      <p className={`guardian-chat-message-preview ${hasUnread ? 'unread' : ''}`} id="message">
                        {lastMsgText}
                      </p>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                        <span className="guardian-chat-role-badge">
                          {val.peer_role || val.role || 'Advocate'}
                        </span>
                        {hasUnread && (
                          <span className="guardian-unread-badge" title={`${val.unread_count} unread messages`}>
                            {val.unread_count > 99 ? '99+' : val.unread_count}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Column - Active Chat Conversation or Welcome Splash */}
        <div className="guardian-chat-convo" id="convo">
          {(!activeConvKey || !activeConv) ? (
            <div className="guardian-chat-welcome-container">
              <div className="guardian-chat-welcome-content">
                <div className="guardian-chat-welcome-icon-wrapper">
                  <img
                    src="/Guardian.png"
                    alt="Guardian Logo"
                    className="guardian-chat-welcome-logo"
                  />
                </div>

                <h2 className="guardian-chat-welcome-title">Welcome to Guardian Chats</h2>
                <p className="guardian-chat-welcome-subtitle">
                  Confidential, End-to-End Encrypted Legal Channels for Verified Advocates & Citizens
                </p>

                <div className="guardian-chat-welcome-features">
                  <div className="guardian-welcome-feature-card">
                    <span className="feature-icon">🔒</span>
                    <div className="feature-text">
                      <strong>Attorney-Client Privilege</strong>
                      <span>Strictly isolated 1-to-1 encrypted communications</span>
                    </div>
                  </div>

                  <div className="guardian-welcome-feature-card">
                    <span className="feature-icon">📁</span>
                    <div className="feature-text">
                      <strong>Legal Document & Evidence Vault</strong>
                      <span>Securely exchange agreements, affidavits, and case petitions</span>
                    </div>
                  </div>

                  <div className="guardian-welcome-feature-card">
                    <span className="feature-icon">⚡</span>
                    <div className="feature-text">
                      <strong>Instant Live Updates</strong>
                      <span>Real-time delivery status & WhatsApp-style number notifications</span>
                    </div>
                  </div>
                </div>

                <div className="guardian-chat-welcome-action-hint">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H6l-2 2V4h16v12z"/>
                  </svg>
                  <span>Select an Advocate from the left sidebar to start consultation</span>
                </div>

                <div className="guardian-chat-welcome-lock-footer">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="#966125">
                    <path d="M18 8h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm-6 9c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2zm3.1-9H8.9V6c0-1.71 1.39-3.1 3.1-3.1 1.71 0 3.1 1.39 3.1 3.1v2z"/>
                  </svg>
                  <span>End-to-end encrypted with Indian Judicial System compliance</span>
                </div>
              </div>
            </div>
          ) : (
            <>
              {/* WhatsApp-Style Header */}
              <div className="guardian-chat-convo-header">
                <img
                  className="guardian-chat-convo-header-pfp"
                  src={activeConv?.peer_avatar || activeConv?.image || '/download.jpg'}
                  alt={activeConv?.peer_name || activeConv?.name || 'Advocate'}
                  onError={(e) => { e.target.src = '/download.jpg'; }}
                />
                <div className="guardian-chat-convo-header-info">
                  <span className="guardian-chat-convo-header-name">
                    {activeConv?.peer_name || activeConv?.name || 'Advocate'}
                  </span>
                  <span className="guardian-chat-convo-header-status">
                    <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: '#2e7d32', display: 'inline-block' }}></span>
                    {activeConv?.peer_role || activeConv?.role || 'Advocate'} • Confidential Legal Channel
                  </span>
                </div>
              </div>

              {/* Exchanges Stream */}
              <div className="guardian-chat-exchanges" id="exchanges">
                {messages.map((msg, index) => {
                  const role = (msg.sender_role || '').toLowerCase();
                  const isMine = role === 'user' || msg.sender_id === userId;
                  const msgTime = msg.time || (msg.created_at ? new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Just now');

                  if (isMine) {
                    return (
                      <div key={msg.id || index} className="guardian-chat-receiver" id="receiver">
                        <p id="receiver-exchange">{msg.text || msg.receiver}</p>
                        <span className="guardian-chat-msg-time">{msgTime}</span>
                      </div>
                    );
                  } else {
                    return (
                      <div key={msg.id || index} className="guardian-chat-sender" id="sender">
                        <p id="sender-exchange">{msg.text || msg.sender}</p>
                        <span className="guardian-chat-msg-time" style={{ color: '#777' }}>{msgTime}</span>
                      </div>
                    );
                  }
                })}
                <div ref={chatBottomRef} />
              </div>

              {/* Bottom Texting Input Bar */}
              <div className="guardian-chat-texting" id="texting">
                <input
                  className="guardian-chat-messager"
                  id="messager"
                  type="text"
                  placeholder="Message Here..."
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  onKeyDown={handleKeyDown}
                />
                <button className="guardian-chat-sendbtn" onClick={handleSend}>
                  <span>Send</span>
                  <svg style={{ width: '13px', height: '13px', fill: 'white' }} viewBox="0 0 24 24">
                    <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
                  </svg>
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default UserChatPage;
