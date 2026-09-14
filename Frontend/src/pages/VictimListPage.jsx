import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import HelplineFooter from '../components/HelplineFooter';
import { victimService } from '../services/api';

const VictimListPage = () => {
  const navigate = useNavigate();
  const [victims, setVictims] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filter, setFilter] = useState('ALL'); // 'ALL' | 'PROPERTY' | 'EMPLOYMENT' | 'CONSUMER'

  useEffect(() => {
    const fetchVictims = async () => {
      try {
        const data = await victimService.getAll();
        setVictims(data);
      } catch (e) {
        console.error('Error fetching victims:', e);
      } finally {
        setLoading(false);
      }
    };
    fetchVictims();
  }, []);

  const filteredVictims = victims.filter((vic) => {
    // Category filter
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

    // Search query filter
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
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#fbfbfb',
      margin: 0,
      padding: 0
    }}>
      {/* Top Navbar */}
      <Navbar />

      {/* Main Page Area */}
      <div style={{
        flex: 1,
        padding: '30px 40px 60px 40px',
        maxWidth: '1300px',
        margin: '0 auto',
        width: '100%',
        boxSizing: 'border-box'
      }}>
        <h1 style={{
          textAlign: 'center',
          fontFamily: '"home-font", Cinzel, serif',
          textShadow: '0px 0px 2px rgba(0,0,0,0.5)',
          fontSize: '34px',
          color: '#333',
          marginBottom: '20px'
        }}>
          Victim List
        </h1>

        {/* Simple & Clean Search Bar and Filters */}
        <div style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '14px',
          marginBottom: '35px'
        }}>
          {/* Simple Search Input */}
          <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search victims..."
              style={{
                width: '280px',
                padding: '8px 32px 8px 14px',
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

          {/* Simple Clean Filters */}
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={() => setFilter('ALL')}
              style={{
                padding: '6px 16px',
                borderRadius: '20px',
                border: '1.5px solid #966125',
                backgroundColor: filter === 'ALL' ? '#966125' : '#ffffff',
                color: filter === 'ALL' ? '#ffffff' : '#966125',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '13px',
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
                padding: '6px 16px',
                borderRadius: '20px',
                border: '1.5px solid #966125',
                backgroundColor: filter === 'PROPERTY' ? '#966125' : '#ffffff',
                color: filter === 'PROPERTY' ? '#ffffff' : '#966125',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '13px',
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
                padding: '6px 16px',
                borderRadius: '20px',
                border: '1.5px solid #966125',
                backgroundColor: filter === 'EMPLOYMENT' ? '#966125' : '#ffffff',
                color: filter === 'EMPLOYMENT' ? '#ffffff' : '#966125',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '13px',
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
                padding: '6px 16px',
                borderRadius: '20px',
                border: '1.5px solid #966125',
                backgroundColor: filter === 'CONSUMER' ? '#966125' : '#ffffff',
                color: filter === 'CONSUMER' ? '#ffffff' : '#966125',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '13px',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              Consumer
            </button>
          </div>
        </div>

        {loading ? (
          <div style={{ textAlign: 'center', padding: '50px', fontSize: '18px', color: '#966125' }}>
            Loading victims...
          </div>
        ) : filteredVictims.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666', fontFamily: '"home-para", Cinzel, serif' }}>
            No victims found matching your search.
          </div>
        ) : (
          <div style={{
            display: 'flex',
            flexDirection: 'row',
            flexWrap: 'wrap',
            gap: '40px',
            justifyContent: 'center',
            alignItems: 'center'
          }}>
            {filteredVictims.map((vic) => (
              <div
                key={vic.id}
                onClick={() => navigate(`/profile/user/${vic.id}`)}
                style={{
                  height: '400px',
                  width: '300px',
                  backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexDirection: 'column',
                  textAlign: 'center',
                  borderRadius: '40px',
                  color: 'white',
                  boxShadow: '0px 0px 8px rgba(0, 0, 0, 0.4)',
                  cursor: 'pointer',
                  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                  padding: '20px',
                  boxSizing: 'border-box'
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)';
                  e.currentTarget.style.transform = 'translateY(-6px)';
                  e.currentTarget.style.boxShadow = '0px 10px 20px rgba(0,0,0,0.3)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)';
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.boxShadow = '0px 0px 8px rgba(0, 0, 0, 0.4)';
                }}
              >
                <img
                  src={vic.image || '/download.jpg'}
                  alt={vic.name}
                  style={{
                    borderRadius: '50%',
                    height: '180px',
                    width: '180px',
                    objectFit: 'cover',
                    boxShadow: '0px 0px 8px black',
                    border: '3px solid rgba(255,255,255,0.3)'
                  }}
                  onError={(e) => {
                    e.target.src = '/download.jpg';
                  }}
                />

                <h2 style={{
                  margin: '18px 0 8px 0',
                  fontFamily: '"home-font", Cinzel, serif',
                  fontSize: '18px',
                  textShadow: '0px 0px 2px black',
                  letterSpacing: '0.5px'
                }}>
                  {vic.name}
                </h2>

                <p style={{
                  margin: 0,
                  padding: '0 15px',
                  textAlign: 'justify',
                  fontFamily: '"home-cred", Georgia, serif',
                  fontSize: '12px',
                  lineHeight: '1.4',
                  textShadow: '0px 0px 1px black',
                  display: '-webkit-box',
                  WebkitLineClamp: 4,
                  WebkitBoxOrient: 'vertical',
                  overflow: 'hidden'
                }}>
                  {vic.description}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Helpline Footer */}
      <HelplineFooter wide={true} />
    </div>
  );
};

export default VictimListPage;
