import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import HelplineFooter from '../components/HelplineFooter';

const HomePage = () => {
  const navigate = useNavigate();
  const [showSignUpModal, setShowSignUpModal] = useState(false);

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundImage: 'linear-gradient(to right, rgba(0, 0, 0, 0.25), rgb(255, 255, 255))',
      color: '#333',
      overflowX: 'hidden'
    }}>
      {/* Front Hero Section */}
      <div style={{
        maxWidth: '1350px',
        margin: '0 auto',
        width: '100%',
        padding: '40px 45px 25px 45px',
        display: 'grid',
        gridTemplateColumns: '1.3fr 0.9fr',
        alignItems: 'center',
        gap: '30px',
        boxSizing: 'border-box'
      }}>
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          minWidth: 0
        }}>
          <h1 style={{
            fontFamily: '"home-font", Cinzel, serif',
            fontSize: 'clamp(46px, 6.2vw, 92px)',
            background: '-webkit-linear-gradient(#dd8d32, #8f6703)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            margin: 0,
            lineHeight: 1.1,
            fontWeight: 'bold',
            letterSpacing: '1px',
            paddingRight: '15px',
            whiteSpace: 'nowrap',
            display: 'inline-block'
          }}>
            GUARDIAN
          </h1>

          <div style={{
            height: '4px',
            width: '100%',
            maxWidth: '560px',
            backgroundColor: '#8f6703',
            margin: '10px 0 16px 0',
            borderRadius: '2px'
          }}></div>

          <p style={{
            fontFamily: '"home-para", Cinzel, serif',
            fontSize: 'clamp(20px, 2.6vw, 32px)',
            margin: '0 0 25px 0',
            color: '#8f6703',
            fontWeight: 600,
            letterSpacing: '0.5px'
          }}>
            Justice made accessible
          </p>

          <div style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '15px',
            marginTop: '5px'
          }}>
            <button
              onClick={() => navigate('/signin?role=advocate')}
              style={{
                height: '44px',
                padding: '0 25px',
                borderRadius: '22px',
                border: 'none',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '15px',
                fontWeight: 600,
                backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                color: 'white',
                boxShadow: '0px 2px 6px rgba(0, 0, 0, 0.4)',
                cursor: 'pointer',
                transition: 'all 0.3s'
              }}
              onMouseEnter={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)'}
              onMouseLeave={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)'}
            >
              Sign in as Advocate
            </button>

            <button
              onClick={() => navigate('/signin?role=user')}
              style={{
                height: '44px',
                padding: '0 25px',
                borderRadius: '22px',
                border: 'none',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '15px',
                fontWeight: 600,
                backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                color: 'white',
                boxShadow: '0px 2px 6px rgba(0, 0, 0, 0.4)',
                cursor: 'pointer',
                transition: 'all 0.3s'
              }}
              onMouseEnter={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)'}
              onMouseLeave={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)'}
            >
              Sign in as User
            </button>

            <button
              onClick={() => setShowSignUpModal(true)}
              style={{
                height: '44px',
                padding: '0 25px',
                borderRadius: '22px',
                border: 'none',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '15px',
                fontWeight: 600,
                backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                color: 'white',
                boxShadow: '0px 2px 6px rgba(0, 0, 0, 0.4)',
                cursor: 'pointer',
                transition: 'all 0.3s'
              }}
              onMouseEnter={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)'}
              onMouseLeave={(e) => e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)'}
            >
              Sign up
            </button>
          </div>
        </div>

        <div style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center'
        }}>
          <img
            src="/Justice.png"
            alt="Lady Justice"
            style={{
              maxHeight: '480px',
              maxWidth: '100%',
              objectFit: 'contain',
              filter: 'drop-shadow(0 10px 15px rgba(0,0,0,0.25))'
            }}
            onError={(e) => {
              e.target.src = '/Guardian.png';
            }}
          />
        </div>
      </div>

      {/* Description Section */}
      <div style={{
        backgroundImage: 'linear-gradient(to bottom right, #c78334, #7c5a04)',
        width: '100%',
        margin: '30px 0 0 0',
        padding: '30px 0',
        boxSizing: 'border-box'
      }}>
        {/* Top Full-Width Line */}
        <div style={{
          height: '2px',
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          width: '90%',
          maxWidth: '1250px',
          margin: '0 auto 30px auto'
        }}></div>

        {/* Content Container */}
        <div style={{
          maxWidth: '1250px',
          width: '90%',
          margin: '0 auto',
          display: 'flex',
          flexDirection: 'row',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '50px',
          flexWrap: 'wrap',
          boxSizing: 'border-box'
        }}>
          <div style={{
            flex: '1 1 650px',
            color: 'white',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px',
            fontFamily: '"home-cred", Georgia, serif',
            fontSize: '15px',
            lineHeight: 1.65,
            textAlign: 'justify'
          }}>
            <h2 style={{
              fontFamily: '"home-font", Cinzel, serif',
              fontSize: '28px',
              margin: 0,
              letterSpacing: '1px'
            }}>
              GUARDIAN
            </h2>
            <hr style={{ border: 'none', height: '1px', backgroundColor: 'rgba(255, 255, 255, 0.6)', margin: '0 0 8px 0', width: '100%' }} />

            <p style={{ margin: 0 }}>
              Guardian is an AI-powered legal support platform designed to make justice accessible, affordable, and understandable for everyone. Legal assistance today is often expensive, slow, and hidden behind complex language that discourages citizens, students, and small businesses from seeking timely help. Guardian removes these barriers by providing instant, plain-language legal guidance without appointments or high consultation costs. Acting as a first line of support, it offers simplified explanations of laws, step-by-step procedural guidance, and assistance with basic legal document drafting.
            </p>
            <p style={{ margin: 0 }}>
              By handling repetitive and informational queries, Guardian reduces the workload on lawyers while ensuring users receive consistent, reliable guidance at any time. Unlike traditional legal tools, Guardian prioritizes clarity and trust, translating complex legal concepts into simple terms while maintaining accuracy through lawyer-verified content. Built to support—not replace—legal professionals, Guardian strengthens the justice ecosystem by improving legal literacy and enabling experts to focus on complex cases.
            </p>
          </div>

          <div style={{
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            flex: '0 0 auto',
            margin: '0 auto'
          }}>
            <img
              src="/Justice2.png"
              alt="Justice Scales"
              style={{
                height: '220px',
                width: '220px',
                borderRadius: '50%',
                boxShadow: '0px 0px 15px rgba(0, 0, 0, 0.5)',
                border: '5px solid #aa7b05',
                objectFit: 'cover'
              }}
              onError={(e) => {
                e.target.src = '/Guardian.png';
              }}
            />
          </div>
        </div>

        {/* Bottom Full-Width Line */}
        <div style={{
          height: '2px',
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          width: '90%',
          maxWidth: '1250px',
          margin: '30px auto 0 auto'
        }}></div>
      </div>

      {/* Helpline Footer */}
      <HelplineFooter wide={true} />

      {/* Sign Up Role Choice Modal */}
      {showSignUpModal && (
        <div className="modal" onClick={() => setShowSignUpModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ textAlign: 'center' }}>
            <span className="close-btn" onClick={() => setShowSignUpModal(false)}>&times;</span>
            <h2 style={{ fontFamily: '"home-font", Cinzel, serif', color: '#c78334', marginBottom: '20px' }}>
              Create an Account
            </h2>
            <p style={{ marginBottom: '25px', color: '#666', fontSize: '15px' }}>
              Choose your role to get started with Guardian
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
              <button
                className="save-btn"
                onClick={() => {
                  setShowSignUpModal(false);
                  navigate('/register/advocate');
                }}
              >
                Register as Advocate
              </button>
              <button
                className="save-btn"
                style={{ backgroundColor: '#966125' }}
                onClick={() => {
                  setShowSignUpModal(false);
                  navigate('/register/user');
                }}
              >
                Register as User / Victim
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default HomePage;
