import React from 'react';

const HelplineFooter = ({ wide = false, compact = false }) => {
  return (
    <footer style={{
      display: 'flex',
      flexDirection: 'column',
      gap: compact ? '4px' : '8px',
      justifyContent: 'center',
      alignItems: 'center',
      color: 'white',
      backgroundImage: 'linear-gradient(to bottom right, #c78334, #7c5a04)',
      boxShadow: '0px -2px 10px rgba(0, 0, 0, 0.15)',
      fontFamily: '"home-cred", Georgia, serif',
      padding: compact ? '10px 20px 12px 20px' : '18px 20px 22px 20px',
      marginTop: 'auto',
      width: '100%',
      boxSizing: 'border-box'
    }}>
      <h2 style={{
        fontFamily: '"home-font", "title", Cinzel, serif',
        margin: 0,
        padding: 0,
        fontSize: compact ? '17px' : '20px',
        letterSpacing: '1px'
      }}>
        For Queries Contact
      </h2>
      <hr style={{
        width: '90%',
        maxWidth: '1250px',
        border: 'none',
        backgroundColor: 'rgba(255, 255, 255, 0.8)',
        height: '1.5px',
        margin: compact ? '4px 0 6px 0' : '6px 0 8px 0'
      }} />
      <p style={{ margin: 0, fontWeight: 'bold', fontSize: compact ? '13px' : '14px' }}>
        Phone Number: +91 98765 43210
      </p>
      <p style={{ margin: 0, fontWeight: 'bold', fontSize: compact ? '13px' : '14px' }}>
        Mail Id: support@guardianlegal.in
      </p>
    </footer>
  );
};

export default HelplineFooter;
