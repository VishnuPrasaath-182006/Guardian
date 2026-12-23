import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import HelplineFooter from '../components/HelplineFooter';
import {
  victimService,
  getStoredUser,
  getCanonicalEntityId,
  isPairConnected
} from '../services/api';

const VictimListPage = () => {
  const navigate = useNavigate();
  const storedUser = getStoredUser();
  const userRole = storedUser?.role || 'Advocate';
  const myEntityId = getCanonicalEntityId(storedUser?.name || storedUser?.email || storedUser?.id, userRole);

  const [victims, setVictims] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [filter, setFilter] = useState('ALL'); // 'ALL' | 'PROPERTY' | 'EMPLOYMENT' | 'CONSUMER'

  useEffect(() => {
    let active = true;
    const fetchVictims = async (isInitial = false) => {
      try {
        const data = await victimService.getAll();
        if (active) {
          setVictims(data);
          setError('');
        }
      } catch (e) {
        if (active) {
          setError(e?.response?.data?.detail || 'Unable to load registered users right now.');
        }
      } finally {
        if (active && isInitial) setLoading(false);
      }
    };
    fetchVictims(true);
    const interval = setInterval(() => fetchVictims(false), 15000);
    const onFocus = () => fetchVictims(false);
    window.addEventListener('focus', onFocus);
    return () => {
      active = false;
      clearInterval(interval);
      window.removeEventListener('focus', onFocus);
    };
  }, []);

  const handleCardClick = (vic) => {
    const peerEntityId = getCanonicalEntityId(vic.name || vic.id, 'User');
    const connected = isPairConnected(myEntityId, peerEntityId);

    if (connected) {
      const targetRoute = userRole.toLowerCase() === 'advocate' ? '/advocate/messages' : '/user/messages';
      navigate(targetRoute, {
        state: {
          selectPeerId: peerEntityId,
          selectPeerName: vic.name,
          selectPeerRole: 'User',
          selectPeerAvatar: vic.image || '/download.jpg'
        }
      });
    } else {
      navigate(`/profile/user/${vic.id}`);
    }
  };

  const filteredVictims = victims.filter((vic) => {
    let matchesCategory = true;
    if (filter === 'PROPERTY') {
      matchesCategory = vic.category === 'Property' ||
        vic.categories?.includes('Property') ||
        vic.caseTitle?.toLowerCase().includes('property') ||
        vic.caseTitle?.toLowerCase().includes('tenancy') ||
        vic.caseTitle?.toLowerCase().includes('boundary') ||
        vic.description?.toLowerCase().includes('land') ||
        vic.description?.toLowerCase().includes('deposit');
    } else if (filter === 'EMPLOYMENT') {
      matchesCategory = vic.category === 'Employment' ||
        vic.categories?.includes('Employment') ||
        vic.caseTitle?.toLowerCase().includes('employment') ||
        vic.caseTitle?.toLowerCase().includes('termination') ||
        vic.description?.toLowerCase().includes('service');
    } else if (filter === 'CONSUMER') {
      matchesCategory = vic.category === 'Consumer' ||
        vic.categories?.includes('Consumer') ||
        vic.caseTitle?.toLowerCase().includes('consumer') ||
        vic.caseTitle?.toLowerCase().includes('fraud') ||
        vic.description?.toLowerCase().includes('e-commerce') ||
        vic.description?.toLowerCase().includes('refund');
    }

    if (!matchesCategory) return false;

    if (!searchTerm.trim()) return true;
    const q = searchTerm.toLowerCase().trim();
    return (
      vic.name?.toLowerCase().includes(q) ||
      vic.region?.toLowerCase().includes(q) ||
      vic.caseTitle?.toLowerCase().includes(q) ||
      vic.description?.toLowerCase().includes(q)
    );
  });

  return (
    <div style={{
      height: '100vh',
      maxHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#fbfbfb',
      overflow: 'hidden',
      margin: 0,
      padding: 0
    }}>
      {/* Top Navbar */}
      <Navbar />

      {/* Main Page Area Centered */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        padding: '14px 28px',
        maxWidth: '1250px',
        margin: '0 auto',
        width: '100%',
        boxSizing: 'border-box',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        {/* Top Header & Search Filter */}
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          width: '100%',
          marginTop: '4px'
        }}>
          <h1 style={{
            textAlign: 'center',
            fontFamily: '"home-font", Cinzel, serif',
            textShadow: '0px 0px 2px rgba(0,0,0,0.4)',
            fontSize: '26px',
            color: '#333',
            margin: '0 0 12px 0'
          }}>
            Victim List
          </h1>

          {/* Search Bar and Filters */}
          <div style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            alignItems: 'center',
            gap: '12px',
            marginBottom: '10px'
          }}>
            <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search victims..."
                style={{
                  width: '260px',
                  padding: '7px 30px 7px 14px',
                  borderRadius: '20px',
                  border: '1.5px solid #966125',
                  outline: 'none',
                  fontSize: '13px',
                  fontFamily: '"home-para", Cinzel, serif',
                  backgroundColor: '#ffffff',
                  color: '#333',
                  boxSizing: 'border-box'
                }}
              />
              {searchTerm && (
                <button
                  onClick={() => setSearchTerm('')}
                  style={{
                    position: 'absolute',
                    right: '10px',
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    color: '#888',
                    fontSize: '12px',
                    padding: 0
                  }}
                >
                  ✕
                </button>
              )}
            </div>

            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                onClick={() => setFilter('ALL')}
                style={{
                  padding: '5px 16px',
                  borderRadius: '20px',
                  border: '1.5px solid #966125',
                  backgroundColor: filter === 'ALL' ? '#966125' : '#ffffff',
                  color: filter === 'ALL' ? '#ffffff' : '#966125',
                  fontFamily: '"home-para", Cinzel, serif',
                  fontSize: '12.5px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                All
              </button>

              <button
                onClick={() => setFilter('PROPERTY')}
                style={{
                  padding: '5px 16px',
                  borderRadius: '20px',
                  border: '1.5px solid #966125',
                  backgroundColor: filter === 'PROPERTY' ? '#966125' : '#ffffff',
                  color: filter === 'PROPERTY' ? '#ffffff' : '#966125',
                  fontFamily: '"home-para", Cinzel, serif',
                  fontSize: '12.5px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                Property
              </button>

              <button
                onClick={() => setFilter('EMPLOYMENT')}
                style={{
                  padding: '5px 16px',
                  borderRadius: '20px',
                  border: '1.5px solid #966125',
                  backgroundColor: filter === 'EMPLOYMENT' ? '#966125' : '#ffffff',
                  color: filter === 'EMPLOYMENT' ? '#ffffff' : '#966125',
                  fontFamily: '"home-para", Cinzel, serif',
                  fontSize: '12.5px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                Employment
              </button>

              <button
                onClick={() => setFilter('CONSUMER')}
                style={{
                  padding: '5px 16px',
                  borderRadius: '20px',
                  border: '1.5px solid #966125',
                  backgroundColor: filter === 'CONSUMER' ? '#966125' : '#ffffff',
                  color: filter === 'CONSUMER' ? '#ffffff' : '#966125',
                  fontFamily: '"home-para", Cinzel, serif',
                  fontSize: '12.5px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                Consumer
              </button>
            </div>
          </div>
        </div>

        {/* Center Cards Container */}
        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px', fontSize: '16px', color: '#966125', margin: 'auto' }}>
            Loading victims...
          </div>
        ) : error ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#c62828', fontFamily: '"home-para", Cinzel, serif', fontSize: '14px', margin: 'auto' }}>
            {error}
          </div>
        ) : filteredVictims.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666', fontFamily: '"home-para", Cinzel, serif', fontSize: '14px', margin: 'auto' }}>
            No victims found matching your search.
          </div>
        ) : (
          <div style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            alignItems: 'center',
            gap: '30px',
            width: '100%',
            maxWidth: '1150px',
            margin: 'auto 0'
          }}>
            {filteredVictims.map((vic) => {
              const peerEntityId = getCanonicalEntityId(vic.name || vic.id, 'User');
              const connected = isPairConnected(myEntityId, peerEntityId);

              return (
                <div
                  key={vic.id}
                  onClick={() => handleCardClick(vic)}
                  style={{
                    width: '270px',
                    height: '345px',
                    backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    textAlign: 'center',
                    borderRadius: '34px',
                    color: 'white',
                    boxShadow: '0px 4px 14px rgba(0, 0, 0, 0.25)',
                    cursor: 'pointer',
                    transition: 'all 0.25s cubic-bezier(0.4, 0, 0.2, 1)',
                    padding: '20px 16px 18px 16px',
                    boxSizing: 'border-box'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #b5762d, #6d4e03)';
                    e.currentTarget.style.transform = 'translateY(-5px)';
                    e.currentTarget.style.boxShadow = '0px 10px 22px rgba(0,0,0,0.35)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)';
                    e.currentTarget.style.transform = 'translateY(0)';
                    e.currentTarget.style.boxShadow = '0px 4px 14px rgba(0, 0, 0, 0.25)';
                  }}
                >
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: '100%' }}>
                    <img
                      src={vic.image || '/download.jpg'}
                      alt={vic.name}
                      style={{
                        borderRadius: '50%',
                        height: '105px',
                        width: '105px',
                        objectFit: 'cover',
                        boxShadow: '0px 2px 8px rgba(0,0,0,0.45)',
                        border: '3px solid rgba(255,255,255,0.45)',
                        marginBottom: '8px'
                      }}
                      onError={(e) => {
                        e.target.src = '/download.jpg';
                      }}
                    />

                    <h2 style={{
                      margin: '4px 0 2px 0',
                      fontFamily: '"home-font", Cinzel, serif',
                      fontSize: '16px',
                      textShadow: '0px 0px 2px black',
                      letterSpacing: '0.4px',
                      textAlign: 'center',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      width: '100%'
                    }}>
                      {vic.name}
                    </h2>

                    <span style={{
                      fontSize: '11.5px',
                      color: '#ffe082',
                      fontFamily: '"home-para", Cinzel, serif',
                      marginBottom: '6px',
                      textAlign: 'center'
                    }}>
                      {vic.region ? `${vic.region} • ` : ''}{vic.caseTitle || vic.category || 'User Case'}
                    </span>

                    <p style={{
                      margin: 0,
                      padding: '0 8px',
                      textAlign: 'center',
                      fontFamily: '"home-cred", Georgia, serif',
                      fontSize: '11.5px',
                      lineHeight: '1.4',
                      color: 'rgba(255,255,255,0.9)',
                      display: '-webkit-box',
                      WebkitLineClamp: 3,
                      WebkitBoxOrient: 'vertical',
                      overflow: 'hidden'
                    }}>
                      {vic.description}
                    </p>
                  </div>

                  <div style={{ width: '100%', display: 'flex', justifyContent: 'center', marginTop: '10px' }}>
                    {connected ? (
                      <span style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        backgroundColor: '#2e7d32',
                        color: '#ffffff',
                        padding: '5px 16px',
                        borderRadius: '14px',
                        fontSize: '11.5px',
                        fontWeight: 'bold',
                        boxShadow: '0 2px 6px rgba(0,0,0,0.2)'
                      }}>
                        💬 Connected • Chat Now
                      </span>
                    ) : (
                      <span style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        backgroundColor: 'rgba(255, 255, 255, 0.18)',
                        border: '1px solid rgba(255, 255, 255, 0.45)',
                        color: '#ffffff',
                        padding: '5px 14px',
                        borderRadius: '14px',
                        fontSize: '11.5px',
                        fontWeight: 600
                      }}>
                        View Profile / Connect +
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        <div style={{ height: '4px' }}></div>
      </div>

      {/* Helpline Footer */}
      <HelplineFooter wide={true} compact={false} />
    </div>
  );
};

export default VictimListPage;
