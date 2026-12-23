import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import HelplineFooter from '../components/HelplineFooter';
import {
  advocateService,
  getStoredUser,
  directMessageService,
  getCanonicalEntityId,
  formatProperName,
  formatTimeAgo,
  getConnectionStatus,
  isPairConnected,
  setPairConnected,
  acceptConnectionNotification,
  rejectConnectionNotification,
  addConnectionNotification,
  getPendingNetworkInvitations,
  getConnectionNotifications
} from '../services/api';

const AdvocateProfilePage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const storedUser = getStoredUser();

  const [advocate, setAdvocate] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('none');
  const [connecting, setConnecting] = useState(false);
  const [notConnectedWarning, setNotConnectedWarning] = useState('');
  const [connectionSuccess, setConnectionSuccess] = useState('');
  const [pendingInvitations, setPendingInvitations] = useState([]);

  const userRole = storedUser?.role || 'Advocate';
  const myEntityId = getCanonicalEntityId(storedUser?.name || storedUser?.email || storedUser?.id || 'advocate_vishnu_prasaath', userRole);
  const myName = storedUser?.name || (storedUser?.email ? formatProperName(storedUser.email) : 'Vishnu prasaath S');

  const isOwnProfile = !id || id === 'me' || String(id) === String(storedUser?.id) || getCanonicalEntityId(id, 'Advocate') === myEntityId;

  const refreshInvitations = () => {
    const pending = getPendingNetworkInvitations(myEntityId);
    setPendingInvitations(pending);
  };

  useEffect(() => {
    refreshInvitations();
    window.addEventListener('guardian_notifications_updated', refreshInvitations);
    window.addEventListener('guardian_realtime_notification', refreshInvitations);
    window.addEventListener('storage', refreshInvitations);
    const notifTimer = setInterval(refreshInvitations, 2500);

    return () => {
      window.removeEventListener('guardian_notifications_updated', refreshInvitations);
      window.removeEventListener('guardian_realtime_notification', refreshInvitations);
      window.removeEventListener('storage', refreshInvitations);
      clearInterval(notifTimer);
    };
  }, [myEntityId]);

  useEffect(() => {
    const fetchAdvocate = async () => {
      try {
        const backendConvs = await directMessageService.getConversations(myEntityId, myName, userRole);
        if (Array.isArray(backendConvs)) {
          backendConvs.forEach(b => {
            if (b.peer_id) {
              setPairConnected(myEntityId, b.peer_id);
            }
          });
        }
      } catch (e) {}

      if (id && !isOwnProfile) {
        const data = await advocateService.getById(id);
        setAdvocate(data);
        const peerEntityId = getCanonicalEntityId(data?.name || id, 'Advocate');
        const status = getConnectionStatus(myEntityId, peerEntityId);
        setConnectionStatus(status);
        if (status === 'rejected') {
          setNotConnectedWarning(`Adv. ${data?.name || 'Advocate'} declined the connection request. You can send a new request if needed.`);
        }
      } else {
        setAdvocate({
          name: storedUser?.name || "Vishnu prasaath S",
          role: "Advocate",
          email: storedUser?.email || "advocate@guardianlegal.in",
          phone: storedUser?.phone || "+91 98765 43210",
          region: storedUser?.region || "Coimbatore",
          image: storedUser?.image || "/download.jpg",
          cases: storedUser?.cases || storedUser?.caseTitle || "Consumer Protection, Banking & Arbitration",
          description: storedUser?.description || "Specialized in consumer court litigations, banking recovery regulations, and commercial arbitration."
        });
      }
    };
    fetchAdvocate();
  }, [id, storedUser, myEntityId, myName, userRole, isOwnProfile]);

  const handleConnect = async () => {
    if ((connectionStatus !== 'none' && connectionStatus !== 'rejected') || connecting || !advocate) return;
    setConnecting(true);
    setNotConnectedWarning('');

    const peerEntityId = getCanonicalEntityId(advocate.name || advocate.id, 'Advocate');

    try {
      await addConnectionNotification({
        recipientId: peerEntityId,
        senderId: myEntityId,
        senderName: myName,
        senderRole: userRole,
        senderAvatar: storedUser?.image || '/download.jpg',
        senderHeadline: storedUser?.cases || storedUser?.caseTitle || `${userRole} on Guardian Legal Network`
      });

      setConnectionStatus('pending');
      setConnectionSuccess(`Connection request sent to Adv. ${advocate.name}! You will receive a notification once they accept.`);
    } catch (e) {
      setConnectionStatus('pending');
    } finally {
      setConnecting(false);
    }
  };

  const handleMessage = () => {
    if (connectionStatus === 'pending') {
      setNotConnectedWarning(`Connection request is pending. Please wait for Adv. ${advocate.name} to accept before sending messages.`);
      return;
    }
    if (connectionStatus === 'rejected') {
      setNotConnectedWarning(`Adv. ${advocate.name} declined the connection request. Please send a new connection request first.`);
      return;
    }
    if (connectionStatus !== 'connected') {
      setNotConnectedWarning("You are not connected yet. Please click 'Connect +' first and wait for approval.");
      return;
    }

    setNotConnectedWarning('');
    const peerEntityId = getCanonicalEntityId(advocate.name || advocate.id, 'Advocate');
    const targetRoute = userRole.toLowerCase() === 'advocate' ? '/advocate/messages' : '/user/messages';

    navigate(targetRoute, {
      state: {
        selectPeerId: peerEntityId,
        selectPeerName: advocate.name,
        selectPeerRole: advocate.role || 'Advocate',
        selectPeerAvatar: advocate.image || '/download.jpg'
      }
    });
  };

  const handleAcceptNotification = async (n) => {
    await acceptConnectionNotification(
      n.id,
      myEntityId,
      n.senderId,
      n.senderName,
      n.senderRole,
      myName,
      userRole,
      storedUser?.image || '/download.jpg'
    );
    refreshInvitations();
  };

  const handleRejectNotification = async (n) => {
    await rejectConnectionNotification(
      n.id,
      myEntityId,
      n.senderId,
      myName,
      userRole,
      storedUser?.image || '/download.jpg'
    );
    refreshInvitations();
  };

  if (!advocate) return null;

  return (
    <div style={{
      height: '100vh',
      maxHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#fbfbfb',
      boxSizing: 'border-box',
      overflowY: 'auto'
    }}>
      <Navbar role={isOwnProfile ? 'Advocate' : undefined} />

      <div style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '12px 24px',
        maxWidth: '960px',
        margin: '0 auto',
        width: '100%',
        boxSizing: 'border-box',
        gap: '12px'
      }}>
        {/* Main Advocate Profile Card */}
        <div style={{
          width: '100%',
          backgroundColor: '#ffffff',
          borderRadius: '16px',
          padding: '18px 24px',
          boxShadow: '0 4px 18px rgba(0,0,0,0.06)',
          border: '1px solid #e7dfd4',
          boxSizing: 'border-box',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px'
        }}>
          {/* Header Row: Avatar + Name/Bar Council + Action Buttons */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '16px',
            borderBottom: '1px solid #f0ebe2',
            paddingBottom: '12px'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <div style={{ position: 'relative' }}>
                <img
                  src={advocate.image || '/download.jpg'}
                  alt={advocate.name}
                  style={{
                    width: '82px',
                    height: '82px',
                    borderRadius: '50%',
                    objectFit: 'cover',
                    border: '3px solid #966125',
                    boxShadow: '0 3px 10px rgba(150, 97, 37, 0.25)',
                    display: 'block'
                  }}
                  onError={(e) => {
                    e.target.src = '/download.jpg';
                  }}
                />
                <span style={{
                  position: 'absolute',
                  bottom: '-4px',
                  left: '50%',
                  transform: 'translateX(-50%)',
                  backgroundColor: '#966125',
                  color: '#ffffff',
                  fontSize: '9.5px',
                  fontWeight: 800,
                  letterSpacing: '0.6px',
                  padding: '2px 8px',
                  borderRadius: '10px',
                  textTransform: 'uppercase',
                  whiteSpace: 'nowrap',
                  boxShadow: '0 2px 4px rgba(0,0,0,0.2)'
                }}>
                  {advocate.role || 'ADVOCATE'}
                </span>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                  <h1 style={{
                    fontFamily: '"title", Cinzel, serif',
                    fontSize: '22px',
                    fontWeight: 700,
                    margin: 0,
                    color: '#2c2317',
                    letterSpacing: '0.5px'
                  }}>
                    Adv. {advocate.name}
                  </h1>
                  <span style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '11px',
                    fontWeight: 600,
                    backgroundColor: '#f6f1e8',
                    color: '#7a521a',
                    padding: '2px 8px',
                    borderRadius: '6px',
                    border: '1px solid #e5dac9'
                  }}>
                    🏛️ {advocate.region || 'Tamil Nadu'}
                  </span>
                </div>

                <p style={{
                  margin: 0,
                  fontSize: '12px',
                  color: '#6b5e51',
                  fontFamily: '"home-cred", serif'
                }}>
                  Verified Legal Counsel • Bar Council of Tamil Nadu & Puducherry
                </p>
              </div>
            </div>

            {/* Top-Right Action Buttons */}
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              {!isOwnProfile ? (
                <>
                  <button
                    onClick={handleConnect}
                    disabled={(connectionStatus !== 'none' && connectionStatus !== 'rejected') || connecting}
                    style={{
                      padding: '7px 18px',
                      borderRadius: '20px',
                      border: 'none',
                      fontFamily: '"home-para", Cinzel, serif',
                      fontSize: '12px',
                      fontWeight: 700,
                      backgroundImage: connectionStatus === 'connected'
                        ? 'linear-gradient(to bottom right, #2e7d32, #1b5e20)'
                        : (connectionStatus === 'pending'
                            ? 'linear-gradient(to bottom right, #e65100, #bf360c)'
                            : 'linear-gradient(to bottom right, #966125, #5a4102)'),
                      color: 'white',
                      boxShadow: '0px 2px 6px rgba(0, 0, 0, 0.25)',
                      cursor: (connectionStatus !== 'none' && connectionStatus !== 'rejected') ? 'default' : 'pointer',
                      opacity: connecting ? 0.7 : 1,
                      transition: 'all 0.2s ease',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px'
                    }}
                  >
                    {connecting ? 'Connecting...' : (connectionStatus === 'connected' ? '✓ Connected' : (connectionStatus === 'pending' ? '⏳ Pending Approval' : (connectionStatus === 'rejected' ? '+ Connect Again' : '+ Connect')))}
                  </button>

                  <button
                    onClick={handleMessage}
                    style={{
                      padding: '7px 18px',
                      borderRadius: '20px',
                      border: '1px solid #966125',
                      fontFamily: '"home-para", Cinzel, serif',
                      fontSize: '12px',
                      fontWeight: 700,
                      backgroundColor: '#ffffff',
                      color: '#966125',
                      boxShadow: '0px 2px 6px rgba(0, 0, 0, 0.08)',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = '#966125';
                      e.currentTarget.style.color = '#ffffff';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = '#ffffff';
                      e.currentTarget.style.color = '#966125';
                    }}
                  >
                    <i className="fas fa-comment-dots"></i> Message
                  </button>
                </>
              ) : (
                <button
                  onClick={() => navigate('/victims')}
                  style={{
                    padding: '8px 22px',
                    borderRadius: '20px',
                    border: 'none',
                    fontFamily: '"home-para", Cinzel, serif',
                    fontSize: '12.5px',
                    fontWeight: 700,
                    backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                    color: 'white',
                    boxShadow: '0px 3px 8px rgba(150, 97, 37, 0.35)',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.transform = 'translateY(-1px)';
                    e.currentTarget.style.boxShadow = '0px 5px 12px rgba(150, 97, 37, 0.45)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.transform = 'translateY(0)';
                    e.currentTarget.style.boxShadow = '0px 3px 8px rgba(150, 97, 37, 0.35)';
                  }}
                >
                  <i className="fas fa-users"></i> Select Victim
                </button>
              )}
            </div>
          </div>

          {/* Structured Details Grid - 2 columns that elegantly fill the card */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: '12px',
            backgroundColor: '#faf8f5',
            padding: '12px 18px',
            borderRadius: '12px',
            border: '1px solid #ede4d8'
          }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
              <span style={{ color: '#966125', fontSize: '14px', marginTop: '1px' }}>⚖️</span>
              <div>
                <span style={{ fontSize: '11px', color: '#8c7b6c', fontWeight: 700, display: 'block', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Practice Areas / Specializations
                </span>
                <span style={{ fontSize: '13px', color: '#2c2317', fontWeight: 600, fontFamily: '"home-cred", serif' }}>
                  {advocate.cases || 'Civil, Criminal & Constitutional Matters'}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
              <span style={{ color: '#966125', fontSize: '14px', marginTop: '1px' }}>🏛️</span>
              <div>
                <span style={{ fontSize: '11px', color: '#8c7b6c', fontWeight: 700, display: 'block', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Court Jurisdiction
                </span>
                <span style={{ fontSize: '13px', color: '#2c2317', fontWeight: 600, fontFamily: '"home-cred", serif' }}>
                  {advocate.region ? `${advocate.region} District & High Court` : 'Madras High Court & Subordinate Courts'}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
              <span style={{ color: '#966125', fontSize: '14px', marginTop: '1px' }}>✉️</span>
              <div>
                <span style={{ fontSize: '11px', color: '#8c7b6c', fontWeight: 700, display: 'block', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Official Email
                </span>
                <span style={{ fontSize: '13px', color: '#2c2317', fontWeight: 600, fontFamily: '"home-cred", serif' }}>
                  {advocate.email || 'advocate@guardianlegal.in'}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
              <span style={{ color: '#966125', fontSize: '14px', marginTop: '1px' }}>📞</span>
              <div>
                <span style={{ fontSize: '11px', color: '#8c7b6c', fontWeight: 700, display: 'block', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Chambers Contact
                </span>
                <span style={{ fontSize: '13px', color: '#2c2317', fontWeight: 600, fontFamily: '"home-cred", serif' }}>
                  {advocate.phone || '+91 98765 43210'} • {advocate.region || 'Tamil Nadu'}
                </span>
              </div>
            </div>
          </div>

          {/* Description / Summary Banner */}
          {advocate.description && (
            <div style={{
              backgroundColor: '#fffdfa',
              padding: '10px 14px',
              borderRadius: '8px',
              border: '1px dashed #decbb6',
              fontSize: '12px',
              color: '#554738',
              lineHeight: 1.45,
              fontFamily: '"home-cred", serif'
            }}>
              <strong>Professional Profile:</strong> {advocate.description}
            </div>
          )}

          {/* Status Warnings */}
          {notConnectedWarning && (
            <div style={{
              padding: '8px 14px',
              borderRadius: '8px',
              backgroundColor: '#fff3cd',
              border: '1px solid #ffeeba',
              color: '#856404',
              fontSize: '12px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}>
              <span>⚠️</span> {notConnectedWarning}
            </div>
          )}

          {connectionSuccess && (
            <div style={{
              padding: '8px 14px',
              borderRadius: '8px',
              backgroundColor: '#d4edda',
              border: '1px solid #c3e6cb',
              color: '#155724',
              fontSize: '12px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}>
              <span>✓</span> {connectionSuccess}
            </div>
          )}
        </div>

        {/* Network Invitations (Shown only if there are pending invitations) */}
        {isOwnProfile && pendingInvitations.length > 0 && (
          <div style={{
            width: '100%',
            backgroundColor: '#ffffff',
            borderRadius: '14px',
            padding: '12px 18px',
            boxShadow: '0px 3px 12px rgba(0,0,0,0.05)',
            border: '1px solid #e5dcce',
            boxSizing: 'border-box'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <h3 style={{
                margin: 0,
                fontFamily: '"home-font", Cinzel, serif',
                fontSize: '14px',
                color: '#493006',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}>
                <span>🔔 Network Invitations</span>
                <span style={{
                  backgroundColor: '#c78334',
                  color: '#ffffff',
                  fontSize: '10px',
                  fontWeight: 700,
                  padding: '1px 6px',
                  borderRadius: '10px'
                }}>
                  {pendingInvitations.length} Pending
                </span>
              </h3>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {pendingInvitations.map((n) => (
                <div
                  key={n.id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '8px 12px',
                    borderRadius: '10px',
                    backgroundColor: '#fffbf2',
                    border: '1px solid #efe7d9'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <img
                      src={n.senderAvatar || '/download.jpg'}
                      alt={n.senderName}
                      style={{ width: '36px', height: '36px', borderRadius: '50%', objectFit: 'cover', border: '1.5px solid #c78334' }}
                      onError={(e) => { e.target.src = '/download.jpg'; }}
                    />

                    <div>
                      <p style={{ margin: 0, fontSize: '13px', fontWeight: 700, color: '#1f2937' }}>
                        {n.senderRole === 'Advocate' && !n.senderName.toLowerCase().startsWith('adv') ? `Adv. ${n.senderName}` : n.senderName}
                      </p>
                      <p style={{ margin: '1px 0 0 0', fontSize: '11px', color: '#666' }}>
                        {n.senderHeadline || `${n.senderRole || 'User'} sent you a connection request`} • {formatTimeAgo(n.timestamp)}
                      </p>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                    <button
                      onClick={() => handleAcceptNotification(n)}
                      style={{
                        padding: '4px 12px',
                        borderRadius: '12px',
                        border: 'none',
                        backgroundImage: 'linear-gradient(to bottom right, #2e7d32, #1b5e20)',
                        color: 'white',
                        fontSize: '11.5px',
                        fontWeight: 700,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '3px',
                        boxShadow: '0 1px 3px rgba(46, 125, 50, 0.3)'
                      }}
                    >
                      ✓ Accept
                    </button>
                    <button
                      onClick={() => handleRejectNotification(n)}
                      style={{
                        padding: '4px 10px',
                        borderRadius: '12px',
                        border: '1px solid #c9bda8',
                        backgroundColor: '#ffffff',
                        color: '#6b583f',
                        fontSize: '11.5px',
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                    >
                      ✕ Ignore
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 3 Quick Action Cards */}
        {isOwnProfile && (
          <div style={{
            width: '100%',
            display: 'grid',
            gridTemplateColumns: 'repeat(3, 1fr)',
            gap: '10px'
          }}>
            <div
              onClick={() => navigate('/victims')}
              style={{
                backgroundColor: 'white',
                padding: '10px 14px',
                borderRadius: '14px',
                boxShadow: '0px 2px 8px rgba(0,0,0,0.04)',
                border: '1px solid #eee',
                cursor: 'pointer',
                transition: 'all 0.2s',
                display: 'flex',
                flexDirection: 'column',
                gap: '3px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.borderColor = '#c78334';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = '#eee';
              }}
            >
              <div style={{
                width: '26px',
                height: '26px',
                borderRadius: '8px',
                backgroundColor: 'rgba(199, 131, 52, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#966125',
                fontSize: '12px',
                marginBottom: '1px'
              }}>
                <i className="fas fa-users"></i>
              </div>
              <h3 style={{ fontFamily: '"home-font", Cinzel, serif', margin: 0, color: '#333', fontSize: '13px' }}>
                SELECT VICTIM
              </h3>
              <p style={{ fontFamily: '"home-cred", serif', fontSize: '11px', color: '#666', margin: 0, lineHeight: 1.3 }}>
                Review client requests, property disputes, and consultation needs.
              </p>
            </div>

            <div
              onClick={() => navigate('/advocates')}
              style={{
                backgroundColor: 'white',
                padding: '10px 14px',
                borderRadius: '14px',
                boxShadow: '0px 2px 8px rgba(0,0,0,0.04)',
                border: '1px solid #eee',
                cursor: 'pointer',
                transition: 'all 0.2s',
                display: 'flex',
                flexDirection: 'column',
                gap: '3px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.borderColor = '#c78334';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = '#eee';
              }}
            >
              <div style={{
                width: '26px',
                height: '26px',
                borderRadius: '8px',
                backgroundColor: 'rgba(199, 131, 52, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#966125',
                fontSize: '12px',
                marginBottom: '1px'
              }}>
                <i className="fas fa-user-friends"></i>
              </div>
              <h3 style={{ fontFamily: '"home-font", Cinzel, serif', margin: 0, color: '#333', fontSize: '13px' }}>
                ADVOCATE NETWORK
              </h3>
              <p style={{ fontFamily: '"home-cred", serif', fontSize: '11px', color: '#666', margin: 0, lineHeight: 1.3 }}>
                Collaborate with colleague legal practitioners across court benches.
              </p>
            </div>

            <div
              onClick={() => navigate('/advocate/messages')}
              style={{
                backgroundColor: 'white',
                padding: '10px 14px',
                borderRadius: '14px',
                boxShadow: '0px 2px 8px rgba(0,0,0,0.04)',
                border: '1px solid #eee',
                cursor: 'pointer',
                transition: 'all 0.2s',
                display: 'flex',
                flexDirection: 'column',
                gap: '3px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.borderColor = '#c78334';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.borderColor = '#eee';
              }}
            >
              <div style={{
                width: '26px',
                height: '26px',
                borderRadius: '8px',
                backgroundColor: 'rgba(199, 131, 52, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#966125',
                fontSize: '12px',
                marginBottom: '1px'
              }}>
                <i className="fas fa-comments"></i>
              </div>
              <h3 style={{ fontFamily: '"home-font", Cinzel, serif', margin: 0, color: '#333', fontSize: '13px' }}>
                DIRECT MESSAGES
              </h3>
              <p style={{ fontFamily: '"home-cred", serif', fontSize: '11px', color: '#666', margin: 0, lineHeight: 1.3 }}>
                Direct client communications, document exchange, and case updates.
              </p>
            </div>
          </div>
        )}
      </div>

      <HelplineFooter wide={true} compact={true} />
    </div>
  );
};

export default AdvocateProfilePage;
