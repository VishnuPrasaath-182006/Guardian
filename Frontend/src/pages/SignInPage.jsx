import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { authService } from '../services/api';

const SignInPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const roleParam = searchParams.get('role');

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please enter your credentials');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const user = await authService.login(email, password, roleParam || '');
      const isAdv = String(roleParam || '').toLowerCase() === 'advocate' || String(user?.role || '').toLowerCase() === 'advocate';
      if (isAdv) {
        navigate('/profile/advocate');
      } else {
        navigate('/profile/user');
      }
    } catch (err) {
      setError(err?.message || 'Invalid email/phone or password. Please create an account first.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      height: '100vh',
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      alignItems: 'center',
      backgroundImage: 'linear-gradient(to right, #00000035, rgb(255, 255, 255))',
      padding: '10px 20px',
      overflow: 'hidden',
      boxSizing: 'border-box'
    }}>
      <div
        onClick={() => navigate('/')}
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: '12px',
          cursor: 'pointer',
          textAlign: 'center'
        }}
      >
        <img
          src="/Guardian.png"
          alt="Guardian Logo"
          style={{
            width: '46px',
            height: '46px',
            borderRadius: '50%',
            backgroundColor: '#ffffff',
            padding: '2px',
            boxShadow: '0 3px 8px rgba(0, 0, 0, 0.25)',
            border: '2px solid #c78334',
            objectFit: 'contain',
            marginBottom: '4px'
          }}
        />
        <h1 style={{
          fontFamily: '"title", "home-font", Cinzel, serif',
          fontSize: '24px',
          margin: 0,
          background: '-webkit-linear-gradient(#dd8d32, #8f6703)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          fontWeight: 'bold',
          letterSpacing: '1.5px',
          lineHeight: 1.1
        }}>
          GUARDIAN
        </h1>
        <p style={{
          fontFamily: '"home-para", Cinzel, serif',
          fontSize: '11px',
          color: '#8f6703',
          fontWeight: 600,
          letterSpacing: '0.8px',
          margin: '2px 0 0 0'
        }}>
          Your Legal Companion
        </p>
      </div>

      <div style={{
        width: '340px',
        maxWidth: '92vw',
        backgroundImage: 'linear-gradient(to bottom right, #c78334, #7c5a04)',
        borderRadius: '35px',
        boxShadow: '0px 0px 10px rgba(0,0,0,0.5)',
        display: 'flex',
        flexDirection: 'column',
        padding: '22px 34px',
        color: 'white',
        alignItems: 'center',
        justifyContent: 'center',
        boxSizing: 'border-box'
      }}>
        <h2 style={{
          fontFamily: '"title", "home-font", Cinzel, serif',
          fontSize: '24px',
          margin: '0 0 4px 0',
          textShadow: '0px 0px 3px rgba(0,0,0,0.5)',
          letterSpacing: '1px'
        }}>
          Sign in
        </h2>

        {roleParam && (
          <span style={{
            fontSize: '11px',
            fontFamily: '"home-para", Cinzel, serif',
            color: '#ffe082',
            marginBottom: '4px'
          }}>
            as {roleParam.toUpperCase()}
          </span>
        )}

        <hr style={{
          width: '100%',
          border: 'none',
          backgroundColor: 'rgba(255,255,255,0.7)',
          height: '1px',
          margin: '4px 0 14px 0'
        }} />

        {error && (
          <div style={{
            backgroundColor: '#d32f2f',
            color: 'white',
            padding: '6px 10px',
            borderRadius: '5px',
            fontSize: '12px',
            marginBottom: '10px',
            textAlign: 'center',
            width: '100%'
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ width: '100%', display: 'flex', flexDirection: 'column' }}>
          <div style={{ marginBottom: '12px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '12px',
              margin: '0 0 4px 0',
              fontWeight: 500
            }}>
              Mail Id or Phone Number
            </p>
            <input
              type="text"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your Mail Id or Phone Number"
              required
              style={{
                width: '100%',
                height: '28px',
                fontFamily: '"home-cred", Georgia, serif',
                borderRadius: '5px',
                border: 'none',
                padding: '0 8px',
                fontSize: '13px',
                outline: 'none',
                boxSizing: 'border-box',
                boxShadow: '0px 0px 2px rgba(0,0,0,0.3)'
              }}
            />
          </div>

          <div style={{ marginBottom: '12px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '12px',
              margin: '0 0 4px 0',
              fontWeight: 500
            }}>
              Password
            </p>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your Password"
              required
              style={{
                width: '100%',
                height: '28px',
                fontFamily: '"home-cred", Georgia, serif',
                borderRadius: '5px',
                border: 'none',
                padding: '0 8px',
                fontSize: '13px',
                outline: 'none',
                boxSizing: 'border-box',
                boxShadow: '0px 0px 2px rgba(0,0,0,0.3)'
              }}
            />
          </div>

          <hr style={{
            width: '100%',
            border: 'none',
            backgroundColor: 'rgba(255,255,255,0.7)',
            height: '1px',
            margin: '6px 0 14px 0'
          }} />

          <button
            type="submit"
            disabled={loading}
            style={{
              height: '36px',
              width: '140px',
              borderRadius: '18px',
              border: 'none',
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '14px',
              fontWeight: 600,
              backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
              color: 'white',
              boxShadow: '0px 0px 5px rgba(0, 0, 0, 0.584)',
              cursor: loading ? 'not-allowed' : 'pointer',
              alignSelf: 'center',
              transition: 'all 0.3s'
            }}
            onMouseEnter={(e) => !loading && (e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)')}
            onMouseLeave={(e) => !loading && (e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)')}
          >
            {loading ? 'Signing in...' : 'Submit'}
          </button>
        </form>

        <div style={{ marginTop: '14px', textAlign: 'center', fontSize: '12px', fontFamily: '"home-cred", serif' }}>
          <p style={{ margin: 0 }}>
            Don't have an account?{' '}
            <Link to="/register/user" style={{ color: '#ffe082', textDecoration: 'underline' }}>
              Sign up
            </Link>
          </p>
        </div>
      </div>

      <div style={{ marginTop: '12px', textAlign: 'center' }}>
        <p style={{ fontFamily: '"home-para", Cinzel, serif', fontSize: '13px', color: '#555', margin: 0 }}>
          Click here to move back to{' '}
          <Link to="/" style={{ color: '#8f6703', fontWeight: 'bold' }}>
            Home
          </Link>
        </p>
      </div>
    </div>
  );
};

export default SignInPage;
