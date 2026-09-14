import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import HelplineFooter from '../components/HelplineFooter';
import { advocateService } from '../services/api';

const AdvocateListPage = () => {
  const navigate = useNavigate();
  const [advocates, setAdvocates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filter, setFilter] = useState('ALL'); // 'ALL' | 'CIVIL' | 'CRIMINAL'

  useEffect(() => {
    const fetchAdvocates = async () => {
      try {
        const data = await advocateService.getAll();
        setAdvocates(data);
      } catch (e) {
        console.error('Error fetching advocates:', e);
      } finally {
        setLoading(false);
      }
    };
    fetchAdvocates();
  }, []);

  const filteredAdvocates = advocates.filter((adv) => {
    // Category filter
    let matchesCategory = true;
    if (filter === 'CIVIL') {
      matchesCategory = adv.categories?.includes('Civil') || 
        adv.cases?.toLowerCase().includes('civil') || 
        adv.cases?.toLowerCase().includes('family') || 
        adv.cases?.toLowerCase().includes('land') || 
        adv.cases?.toLowerCase().includes('consumer') || 
        adv.cases?.toLowerCase().includes('property');
    } else if (filter === 'CRIMINAL') {
      matchesCategory = adv.categories?.includes('Criminal') || 
        adv.cases?.toLowerCase().includes('criminal') || 
        adv.cases?.toLowerCase().includes('cyber');
    }

    if (!matchesCategory) return false;

    // Search query filter
    if (!searchTerm.trim()) return true;
    const q = searchTerm.toLowerCase().trim();
    return (
      adv.name?.toLowerCase().includes(q) ||
      adv.region?.toLowerCase().includes(q) ||
      adv.cases?.toLowerCase().includes(q) ||
      adv.description?.toLowerCase().includes(q)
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
          Advocate List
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
              placeholder="Search advocates..."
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
              onClick={() => setFilter('CIVIL')}
              style={{
                padding: '6px 16px',
                borderRadius: '20px',
                border: '1.5px solid #966125',
                backgroundColor: filter === 'CIVIL' ? '#966125' : '#ffffff',
                color: filter === 'CIVIL' ? '#ffffff' : '#966125',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '13px',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              Civil
            </button>

            <button
              onClick={() => setFilter('CRIMINAL')}
              style={{
                padding: '6px 16px',
                borderRadius: '20px',
                border: '1.5px solid #966125',
                backgroundColor: filter === 'CRIMINAL' ? '#966125' : '#ffffff',
                color: filter === 'CRIMINAL' ? '#ffffff' : '#966125',
                fontFamily: '"home-para", Cinzel, serif',
                fontSize: '13px',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              Criminal
            </button>
          </div>
        </div>

        {loading ? (
          <div style={{ textAlign: 'center', padding: '50px', fontSize: '18px', color: '#966125' }}>
            Loading advocates...
          </div>
        ) : filteredAdvocates.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666', fontFamily: '"home-para", Cinzel, serif' }}>
            No advocates found matching your search.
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
            {filteredAdvocates.map((adv) => (
              <div
                key={adv.id}
                onClick={() => navigate(`/profile/advocate/${adv.id}`)}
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
                  src={adv.image || '/download.jpg'}
                  alt={adv.name}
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
                  {adv.name}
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
                  {adv.description}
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

export default AdvocateListPage;
