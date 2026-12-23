import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { authService, getStoredUser, getCanonicalEntityId, hasUnreadConnectionNotifications } from '../services/api';

const Navbar = ({ role }) => {
  const navigate = useNavigate();
  const user = getStoredUser();
  const currentRole = user?.role || role || 'User';

  const [hasProfileNotif, setHasProfileNotif] = useState(false);

  useEffect(() => {
    const checkNotifs = () => {
      if (!user) {
        setHasProfileNotif(false);
        return;
      }
      const myEntityId = getCanonicalEntityId(user.name || user.email || user.id, currentRole);
      setHasProfileNotif(hasUnreadConnectionNotifications(myEntityId));
    };

    checkNotifs();
    window.addEventListener('guardian_notifications_updated', checkNotifs);
    window.addEventListener('storage', checkNotifs);
    const timer = setInterval(checkNotifs, 2000);

    return () => {
      window.removeEventListener('guardian_notifications_updated', checkNotifs);
      window.removeEventListener('storage', checkNotifs);
      clearInterval(timer);
    };
  }, [user, currentRole]);

  const handleLogout = (e) => {
    e.preventDefault();
    authService.logout();
    navigate('/');
  };

  return (
    <nav style={{
      backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      padding: '10px 40px',
      color: 'white',
      boxShadow: '0px 2px 10px rgba(0,0,0,0.35)',
      position: 'relative',
      zIndex: 10,
      flexShrink: 0
    }}>
      <div id="title">
        <Link to="/home" style={{ color: 'white', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '12px' }}>
          <img
            src="/Guardian.png"
            alt="Guardian Logo"
            style={{
              width: '38px',
              height: '38px',
              borderRadius: '50%',
              backgroundColor: '#ffffff',
              padding: '2px',
              boxShadow: '0 0 6px rgba(0,0,0,0.3)',
              border: '2px solid #ffd180',
              objectFit: 'contain'
            }}
          />
          <div style={{ display: 'flex', flexDirection: 'column' }}>
            <h1 style={{
              fontFamily: '"title", "home-font", Cinzel, serif',
              fontSize: '24px',
              margin: 0,
              lineHeight: 1.1,
              letterSpacing: '1px',
              textShadow: '0px 0px 3px rgba(0,0,0,0.6)'
            }}>Guardian</h1>
            <span style={{
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '10px',
              color: '#ffe082',
              letterSpacing: '0.5px',
              marginTop: '1px'
            }}>Your Legal Companion</span>
          </div>
        </Link>
      </div>

      <div style={{
        display: 'flex',
        gap: '30px',
        alignItems: 'center',
        fontFamily: '"Merriweather", Georgia, serif',
        fontSize: '14px'
      }}>
        {currentRole === 'User' ? (
          <>
            <Link to="/advocates" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>Select Advocate</h4>
            </Link>
            <Link to="/chat" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>AI Assistant</h4>
            </Link>
            <Link to="/user/messages" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>Chat</h4>
            </Link>
            <Link to="/profile/user" style={{ color: 'white', textDecoration: 'none', position: 'relative' }}>
              <h4 style={{
                margin: 0,
                fontWeight: 700,
                fontFamily: '"Merriweather", Georgia, serif',
                fontSize: '14px',
                letterSpacing: '0.2px',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}>
                Profile
                {hasProfileNotif && (
                  <span
                    title="New Connection Notification"
                    style={{
                      width: '8px',
                      height: '8px',
                      backgroundColor: '#ffeb3b',
                      borderRadius: '50%',
                      boxShadow: '0 0 6px #ffeb3b, 0 0 10px #ffc107',
                      display: 'inline-block',
                      animation: 'pulse 1.5s infinite'
                    }}
                  />
                )}
              </h4>
            </Link>
          </>
        ) : (
          <>
            <Link to="/advocates" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>Connect with other Advocates</h4>
            </Link>
            <Link to="/victims" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>Select Victim</h4>
            </Link>
            <Link to="/chat" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>AI Assistant</h4>
            </Link>
            <Link to="/advocate/messages" style={{ color: 'white', textDecoration: 'none' }}>
              <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>Chat</h4>
            </Link>
            <Link to="/profile/advocate" style={{ color: 'white', textDecoration: 'none', position: 'relative' }}>
              <h4 style={{
                margin: 0,
                fontWeight: 700,
                fontFamily: '"Merriweather", Georgia, serif',
                fontSize: '14px',
                letterSpacing: '0.2px',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}>
                Profile
                {hasProfileNotif && (
                  <span
                    title="New Connection Notification"
                    style={{
                      width: '8px',
                      height: '8px',
                      backgroundColor: '#ffeb3b',
                      borderRadius: '50%',
                      boxShadow: '0 0 6px #ffeb3b, 0 0 10px #ffc107',
                      display: 'inline-block',
                      animation: 'pulse 1.5s infinite'
                    }}
                  />
                )}
              </h4>
            </Link>
          </>
        )}
        <a href="#logout" onClick={handleLogout} style={{ color: '#ffd180', textDecoration: 'none' }}>
          <h4 style={{ margin: 0, fontWeight: 700, fontFamily: '"Merriweather", Georgia, serif', fontSize: '14px', letterSpacing: '0.2px' }}>Logout</h4>
        </a>
      </div>
    </nav>
  );
};

export default Navbar;
