import React from 'react';

const HelplineFooter = ({ wide = false, compact = false }) => {
  return (
    <footer style={{
      display: 'flex',
      flexDirection: 'column',
      gap: '5px',
      justifyContent: 'center',
      alignItems: 'center',
      color: '#ffffff',
      backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
      boxShadow: '0px -2px 10px rgba(0, 0, 0, 0.15)',
      fontFamily: '"home-cred", Georgia, serif',
      padding: compact ? '11px 24px 13px 24px' : '14px 28px 16px 28px',
      marginTop: 'auto',
      width: '100%',
      boxSizing: 'border-box',
      flexShrink: 0
    }}>
      <h2 style={{
        fontFamily: '"home-font", "title", Cinzel, serif',
        margin: 0,
        padding: 0,
        fontSize: compact ? '15.5px' : '17px',
        letterSpacing: '1.2px',
        fontWeight: 700,
        textTransform: 'uppercase',
        color: '#ffffff'
      }}>
        For Queries Contact
      </h2>
      <div style={{
        width: '90%',
        maxWidth: wide ? '1250px' : '960px',
        height: '1.5px',
        backgroundColor: 'rgba(255, 255, 255, 0.65)',
        margin: '3px 0 5px 0'
      }} />
      <div style={{
        display: 'flex',
        gap: '28px',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: compact ? '13px' : '13.5px',
        fontWeight: 700,
        color: '#ffffff',
        flexWrap: 'wrap'
      }}>
        <span>Phone Number: +91 98765 43210</span>
        <span style={{ opacity: 0.6 }}>|</span>
        <span>Mail Id: support@guardianlegal.in</span>
      </div>
    </footer>
  );
};

export default HelplineFooter;


