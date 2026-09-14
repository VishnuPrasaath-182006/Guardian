import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import HelplineFooter from '../components/HelplineFooter';
import {
  victimService,
  getStoredUser,
  directMessageService,
  getCanonicalEntityId,
  formatProperName,
  isPairConnected,
  setPairConnected,
  addConnectionNotification,
  getConnectionNotifications,
  markConnectionNotificationRead,
  clearAllConnectionNotifications
} from '../services/api';

const UserProfilePage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const storedUser = getStoredUser();

  const [victim, setVictim] = useState(null);
  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [notConnectedWarning, setNotConnectedWarning] = useState('');
  const [connectionSuccess, setConnectionSuccess] = useState('');
  const [notifications, setNotifications] = useState([]);

  const isOwnProfile = !id;

  // Resolve Current User Identity
  const userRole = storedUser?.role || 'User';
  const myEntityId = getCanonicalEntityId(storedUser?.id || storedUser?.email || storedUser?.name || 'user_vishnu_prasaath', userRole);
  const myName = storedUser?.name || (storedUser?.email ? formatProperName(storedUser.email) : 'Vishnu prasaath S');

  useEffect(() => {
    const fetchVictim = async () => {
      if (id) {
        const data = await victimService.getById(id);
        setVictim(data);
        const peerEntityId = getCanonicalEntityId(data?.name || id, 'User');
        setConnected(isPairConnected(myEntityId, peerEntityId));
      } else {
        // Own user profile / dashboard
        setVictim({
          name: storedUser?.name || "Vishnu prasaath S",
          role: "User",
          email: storedUser?.email || "vishnu@guardianlegal.in",
          phone: storedUser?.phone || "+91 9876543210",
          region: storedUser?.region || "Coimbatore",
          image: "/download.jpg",
          caseTitle: "Consumer Product Fraud & Recovery / Legal Advisory",
          costPreference: storedUser?.costPreferences ? `Rs. ${storedUser.costPreferences}` : "Rs. 50,000",
          description: "Active user seeking certified legal representation and procedural advisory."
        });

        // Load connection notifications for own profile
        const notifs = getConnectionNotifications(myEntityId);
        setNotifications(notifs);
      }
    };
    fetchVictim();
  }, [id, storedUser, myEntityId]);

  // Connect Handler
  const handleConnect = async () => {
    if (connected || connecting || !victim) return;
    setConnecting(true);
    setNotConnectedWarning('');

    const peerEntityId = getCanonicalEntityId(victim.name || victim.id, 'User');

    try {
      await directMessageService.connectLawyer(
        peerEntityId,
        victim.name,
        victim.role || 'User',
        myEntityId,
        myName,
        userRole,
        victim.image || '/download.jpg'
      );

      // Persist connected state
      setPairConnected(myEntityId, peerEntityId);

      // Notify the recipient
      addConnectionNotification({
        recipientId: peerEntityId,
        senderId: myEntityId,
        senderName: myName,
        senderRole: userRole,
        senderAvatar: storedUser?.image || '/download.jpg'
      });

      setConnected(true);
      setConnectionSuccess(`Connected successfully with ${victim.name}! You can now send direct messages.`);
    } catch (e) {
      console.error('Connection error:', e);
      setConnected(true);
      setPairConnected(myEntityId, peerEntityId);
    } finally {
      setConnecting(false);
    }
  };

  // Message Handler
  const handleMessage = () => {
    if (!connected) {
      setNotConnectedWarning("You are not connected yet. Please click 'Connect +' first to initiate conversation.");
      return;
    }

    setNotConnectedWarning('');
    const peerEntityId = getCanonicalEntityId(victim.name || victim.id, 'User');
    const targetRoute = userRole.toLowerCase() === 'advocate' ? '/advocate/messages' : '/user/messages';

    navigate(targetRoute, {
      state: {
        selectPeerId: peerEntityId,
        selectPeerName: victim.name,
        selectPeerRole: victim.role || 'User',
        selectPeerAvatar: victim.image || '/download.jpg'
      }
    });
  };

  if (!victim) return null;

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#fbfbfb',
      boxSizing: 'border-box'
    }}>
      {/* Navbar */}
      <Navbar role="User" />

      {/* Main Dashboard / Profile Area */}
      <div style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '24px 20px 30px 20px',
        maxWidth: '1000px',
        margin: '0 auto',
        width: '100%',
        boxSizing: 'border-box'
      }}>
        {/* Profile Card */}
        <div style={{
          display: 'flex',
          flexDirection: 'row',
          gap: '35px',
          alignItems: 'center',
          width: '100%',
          maxWidth: '820px',
          backgroundColor: '#ffffff',
          padding: '28px 35px',
          borderRadius: '26px',
          boxShadow: '0px 4px 18px rgba(0,0,0,0.06)',
          border: '1px solid #ebe5db',
          boxSizing: 'border-box',
          marginBottom: isOwnProfile ? '18px' : '0'
        }}>
          <img
            src={victim.image || '/download.jpg'}
            alt={victim.name}
            style={{
              borderRadius: '50%',
              display: 'inline-block',
              boxShadow: '0px 0px 8px rgba(0,0,0,0.3)',
              border: '4px solid #966125',
              height: '125px',
              width: '125px',
              objectFit: 'cover',
              flexShrink: 0
            }}
            onError={(e) => {
              e.target.src = '/download.jpg';
            }}
          />

          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px', flex: '1 1 auto' }}>
            <h1 style={{
              fontFamily: '"title", Cinzel, serif',
              textShadow: '0px 0px 1px rgba(0,0,0,0.3)',
              margin: 0,
              fontSize: '24px',
              color: '#333'
            }}>
              {victim.name}
            </h1>

            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '16px',
              margin: '0 0 4px 0',
              color: '#966125',
              fontWeight: 'bold'
            }}>
              {victim.role?.toUpperCase() || 'USER'}
            </p>

            <p style={{
              fontFamily: '"home-cred", serif',
              fontSize: '13px',
              textAlign: 'justify',
              margin: '2px 0',
              lineHeight: 1.4,
              color: '#444'
            }}>
              <strong>Case:</strong> {victim.caseTitle || victim.description}
            </p>

            <p style={{
              fontFamily: '"home-cred", serif',
              fontSize: '13px',
              textAlign: 'justify',
              margin: '2px 0',
              lineHeight: 1.4,
              color: '#444'
            }}>
              <strong>Cost Preferences:</strong> {victim.costPreference || 'Rs. 50,000'}
            </p>

            {victim.email && (
              <p style={{
                fontFamily: '"home-cred", serif',
                fontSize: '13px',
                margin: '2px 0',
                color: '#666'
              }}>
                <strong>Email:</strong> {victim.email}
              </p>
            )}

            {/* Warning / Success Messages */}
            {notConnectedWarning && (
              <div style={{
                marginTop: '8px',
                padding: '8px 14px',
                borderRadius: '8px',
                backgroundColor: '#fff3cd',
                border: '1px solid #ffeeba',
                color: '#856404',
                fontSize: '12px',
                fontWeight: 600
              }}>
                {notConnectedWarning}
              </div>
            )}

            {connectionSuccess && (
              <div style={{
                marginTop: '8px',
                padding: '8px 14px',
                borderRadius: '8px',
                backgroundColor: '#d4edda',
                border: '1px solid #c3e6cb',
                color: '#155724',
                fontSize: '12px',
                fontWeight: 600
              }}>
                {connectionSuccess}
              </div>
            )}

            {/* Action Buttons */}
            <div style={{ display: 'flex', gap: '12px', marginTop: '10px' }}>
              {!isOwnProfile ? (
                <>
                  <button
                    onClick={handleConnect}
                    disabled={connected || connecting}
                    style={{
                      height: '34px',
                      padding: '0 20px',
                      borderRadius: '17px',
                      border: 'none',
                      fontFamily: '"home-para", Cinzel, serif',
                      fontSize: '13px',
                      fontWeight: 600,
                      backgroundImage: connected
                        ? 'linear-gradient(to bottom right, #2e7d32, #1b5e20)'
                        : 'linear-gradient(to bottom right, #966125, #5a4102)',
                      color: 'white',
                      boxShadow: '0px 0px 4px rgba(0, 0, 0, 0.4)',
                      cursor: connected ? 'default' : 'pointer',
                      opacity: connecting ? 0.7 : 1,
                      transition: 'all 0.3s'
                    }}
                  >
                    {connecting ? 'Connecting...' : (connected ? 'Connected ✓' : 'Connect +')}
                  </button>

                  <button
                    onClick={handleMessage}
                    style={{
                      height: '34px',
                      padding: '0 20px',
                      borderRadius: '17px',
                      border: 'none',
                      fontFamily: '"home-para", Cinzel, serif',
                      fontSize: '13px',
                      fontWeight: 600,
                      backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                      color: 'white',
                      boxShadow: '0px 0px 4px rgba(0, 0, 0, 0.4)',
                      cursor: 'pointer',
                      transition: 'all 0.3s'
                    }}
                  >
                    Message
                  </button>
                </>
              ) : (
                <button
                  onClick={() => navigate('/advocates')}
                  style={{
                    height: '34px',
                    padding: '0 18px',
                    borderRadius: '17px',
                    border: 'none',
                    fontFamily: '"home-para", Cinzel, serif',
                    fontSize: '13px',
                    fontWeight: 600,
                    backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                    color: 'white',
                    boxShadow: '0px 0px 4px rgba(0, 0, 0, 0.4)',
                    cursor: 'pointer',
                    transition: 'all 0.3s'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)'}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)'}
                >
                  Select Advocate
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Connection Notifications Card (Visible on Own Profile when notifications exist) */}
        {isOwnProfile && notifications.length > 0 && (
          <div style={{
            width: '100%',
            maxWidth: '820px',
            backgroundColor: '#ffffff',
            borderRadius: '20px',
            padding: '20px 24px',
            marginBottom: '18px',
            boxShadow: '0px 4px 15px rgba(0,0,0,0.06)',
            border: '1.5px solid #ffeb3b',
            boxSizing: 'border-box'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <h3 style={{
                margin: 0,
                fontFamily: '"home-font", Cinzel, serif',
                fontSize: '16px',
                color: '#7c4d16',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}>
                <span>🔔 Connection Notifications</span>
                <span style={{
                  backgroundColor: '#ffeb3b',
                  color: '#493006',
                  fontSize: '11px',
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: '10px'
                }}>
                  {notifications.filter(n => !n.read).length} New
                </span>
              </h3>
              <button
                onClick={() => {
                  clearAllConnectionNotifications(myEntityId);
                  setNotifications(notifications.map(n => ({ ...n, read: true })));
                }}
                style={{
                  background: 'none',
                  border: 'none',
                  color: '#966125',
                  fontSize: '12px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  textDecoration: 'underline'
                }}
              >
                Mark all as read
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {notifications.map((n) => (
                <div
                  key={n.id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '12px 16px',
                    borderRadius: '12px',
                    backgroundColor: n.read ? '#fdfcf9' : '#fffde7',
                    border: '1px solid #faeec7'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <img
                      src={n.senderAvatar || '/download.jpg'}
                      alt={n.senderName}
                      style={{ width: '36px', height: '36px', borderRadius: '50%', objectFit: 'cover', border: '2px solid #c78334' }}
                    />
                    <div>
                      <p style={{ margin: 0, fontSize: '13px', fontWeight: 700, color: '#333' }}>
                        {n.senderRole === 'Advocate' ? `Adv. ${n.senderName}` : n.senderName}
                      </p>
                      <p style={{ margin: 0, fontSize: '11px', color: '#777' }}>
                        Connected with you on {new Date(n.timestamp).toLocaleDateString()}
                      </p>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => {
                        markConnectionNotificationRead(n.id);
                        const targetRoute = userRole.toLowerCase() === 'advocate' ? '/advocate/messages' : '/user/messages';
                        navigate(targetRoute, {
                          state: {
                            selectPeerId: n.senderId,
                            selectPeerName: n.senderName,
                            selectPeerRole: n.senderRole || 'Advocate',
                            selectPeerAvatar: n.senderAvatar || '/download.jpg'
                          }
                        });
                      }}
                      style={{
                        padding: '6px 14px',
                        borderRadius: '14px',
                        border: 'none',
                        backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                        color: 'white',
                        fontSize: '12px',
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                    >
                      Chat Now
                    </button>
                    {!n.read && (
                      <button
                        onClick={() => {
                          markConnectionNotificationRead(n.id);
                          setNotifications(notifications.map(item => item.id === n.id ? { ...item, read: true } : item));
                        }}
                        style={{
                          padding: '6px 10px',
                          borderRadius: '14px',
                          border: '1px solid #ccc',
                          backgroundColor: 'white',
                          color: '#666',
                          fontSize: '12px',
                          cursor: 'pointer'
                        }}
                      >
                        Dismiss
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Dashboard Navigation Cards (Visible on User Dashboard) */}
        {isOwnProfile && (
          <div style={{
            width: '100%',
            maxWidth: '820px',
            display: 'grid',
            gridTemplateColumns: 'repeat(3, 1fr)',
            gap: '16px'
          }}>
            <div
              onClick={() => navigate('/advocates')}
              style={{
                backgroundColor: 'white',
                padding: '16px 20px',
                borderRadius: '18px',
                boxShadow: '0px 4px 12px rgba(0,0,0,0.05)',
                border: '1px solid #eee',
                cursor: 'pointer',
                transition: 'all 0.3s',
                display: 'flex',
                flexDirection: 'column',
                gap: '5px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-3px)';
                e.currentTarget.style.borderColor = '#c78334';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = '#eee';
              }}
            >
              <div style={{
                width: '36px',
                height: '36px',
                borderRadius: '10px',
                backgroundColor: 'rgba(199, 131, 52, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#966125',
                fontSize: '16px',
                marginBottom: '2px'
              }}>
                <i className="fas fa-user-tie"></i>
              </div>
              <h3 style={{ fontFamily: '"home-font", Cinzel, serif', margin: 0, color: '#333', fontSize: '15px' }}>
                SELECT ADVOCATE
              </h3>
              <p style={{ fontFamily: '"home-cred", serif', fontSize: '12px', color: '#666', margin: 0, lineHeight: 1.4 }}>
                Browse verified advocates across Tamil Nadu and connect for consultation.
              </p>
            </div>

            <div
              onClick={() => navigate('/chat')}
              style={{
                backgroundColor: 'white',
                padding: '16px 20px',
                borderRadius: '18px',
                boxShadow: '0px 4px 12px rgba(0,0,0,0.05)',
                border: '1px solid #eee',
                cursor: 'pointer',
                transition: 'all 0.3s',
                display: 'flex',
                flexDirection: 'column',
                gap: '5px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-3px)';
                e.currentTarget.style.borderColor = '#c78334';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = '#eee';
              }}
            >
              <div style={{
                width: '36px',
                height: '36px',
                borderRadius: '10px',
                backgroundColor: 'rgba(199, 131, 52, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#966125',
                fontSize: '16px',
                marginBottom: '2px'
              }}>
                <i className="fas fa-robot"></i>
              </div>
              <h3 style={{ fontFamily: '"home-font", Cinzel, serif', margin: 0, color: '#333', fontSize: '15px' }}>
                AI LEGAL ASSISTANT
              </h3>
              <p style={{ fontFamily: '"home-cred", serif', fontSize: '12px', color: '#666', margin: 0, lineHeight: 1.4 }}>
                Ask instant questions on Indian laws, procedures, and consumer rights.
              </p>
            </div>

            <div
              onClick={() => navigate('/messages')}
              style={{
                backgroundColor: 'white',
                padding: '16px 20px',
                borderRadius: '18px',
                boxShadow: '0px 4px 12px rgba(0,0,0,0.05)',
                border: '1px solid #eee',
                cursor: 'pointer',
                transition: 'all 0.3s',
                display: 'flex',
                flexDirection: 'column',
                gap: '5px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-3px)';
                e.currentTarget.style.borderColor = '#c78334';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = '#eee';
              }}
            >
              <div style={{
                width: '36px',
                height: '36px',
                borderRadius: '10px',
                backgroundColor: 'rgba(199, 131, 52, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#966125',
                fontSize: '16px',
                marginBottom: '2px'
              }}>
                <i className="fas fa-comments"></i>
              </div>
              <h3 style={{ fontFamily: '"home-font", Cinzel, serif', margin: 0, color: '#333', fontSize: '15px' }}>
                DIRECT MESSAGES
              </h3>
              <p style={{ fontFamily: '"home-cred", serif', fontSize: '12px', color: '#666', margin: 0, lineHeight: 1.4 }}>
                Chat directly with assigned advocates, upload case docs, and follow up.
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Helpline Footer */}
      <HelplineFooter wide={true} compact={true} />
    </div>
  );
};

export default UserProfilePage;
