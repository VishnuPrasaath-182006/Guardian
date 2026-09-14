import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { authService } from '../services/api';

const AdvocateRegisterPage = () => {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    username: '',
    region: '',
    email: '',
    phone: '',
    password: '',
    confirmPassword: '',
    aadharNumber: '',
    barCouncilNumber: '',
    casePreferences: '',
    description: '',
    profilePic: null
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    const { name, value, files } = e.target;
    if (files) {
      setFormData(prev => ({ ...prev, [name]: files[0] }));
    } else {
      setFormData(prev => ({ ...prev, [name]: value }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.password !== formData.confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    setLoading(true);
    setError('');

    try {
      await authService.register({
        name: formData.username,
        email: formData.email,
        phone: formData.phone,
        password: formData.password,
        region: formData.region,
        role: 'Advocate',
        barCouncilNumber: formData.barCouncilNumber,
        aadhar: formData.aadharNumber,
        cases: formData.casePreferences,
        description: formData.description
      });
      navigate('/advocates');
    } catch (err) {
      setError('Registration error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      padding: '30px 20px',
      backgroundImage: 'linear-gradient(to right, #00000020, rgb(255, 255, 255))'
    }}>
      {/* Centered Brand Header */}
      <div
        onClick={() => navigate('/')}
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: '15px',
          cursor: 'pointer',
          textAlign: 'center'
        }}
      >
        <img
          src="/Guardian.png"
          alt="Guardian Logo"
          style={{
            width: '58px',
            height: '58px',
            borderRadius: '50%',
            backgroundColor: '#ffffff',
            padding: '3px',
            boxShadow: '0 4px 10px rgba(0, 0, 0, 0.25)',
            border: '2.5px solid #c78334',
            objectFit: 'contain',
            marginBottom: '6px'
          }}
        />
        <h1 style={{
          fontFamily: '"title", "home-font", Cinzel, serif',
          fontSize: '28px',
          margin: 0,
          background: '-webkit-linear-gradient(#dd8d32, #8f6703)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          fontWeight: 'bold',
          letterSpacing: '2px',
          lineHeight: 1.1
        }}>
          GUARDIAN
        </h1>
        <p style={{
          fontFamily: '"home-para", Cinzel, serif',
          fontSize: '12px',
          color: '#8f6703',
          fontWeight: 600,
          letterSpacing: '1px',
          margin: '2px 0 0 0'
        }}>
          Your Legal Companion
        </p>
      </div>

      <h2 style={{
        fontFamily: '"title", Cinzel, serif',
        fontSize: '24px',
        marginTop: '5px',
        marginBottom: '15px',
        textShadow: '0px 0px 2px rgba(0,0,0,0.5)',
        textAlign: 'center',
        color: '#333'
      }}>
        Advocate Sign Up
      </h2>

      <div style={{
        paddingTop: '35px',
        paddingBottom: '35px',
        width: '420px',
        maxWidth: '95vw',
        backgroundImage: 'linear-gradient(to bottom right, #c78334, #7c5a04)',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        borderRadius: '50px 0px 50px 0px',
        boxShadow: '0px 0px 14px rgba(0,0,0,0.5)',
        boxSizing: 'border-box'
      }}>
        {error && (
          <div style={{
            backgroundColor: '#d32f2f',
            color: 'white',
            padding: '8px 12px',
            borderRadius: '6px',
            margin: '0 40px 15px 40px',
            fontSize: '13px',
            textAlign: 'center'
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column' }}>
          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Username</p>
            <input
              className="input-box"
              type="text"
              name="username"
              value={formData.username}
              onChange={handleChange}
              placeholder="Enter your Name"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Region</p>
            <select
              name="region"
              value={formData.region}
              onChange={handleChange}
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box',
                backgroundColor: 'white'
              }}
            >
              <option value="" disabled>Select your region</option>
              <option value="Ariyalur">Ariyalur</option>
              <option value="Chennai">Chennai</option>
              <option value="Coimbatore">Coimbatore</option>
              <option value="Cuddalore">Cuddalore</option>
              <option value="Dharmapuri">Dharmapuri</option>
              <option value="Dindigul">Dindigul</option>
              <option value="Erode">Erode</option>
              <option value="Kallakurichi">Kallakurichi</option>
              <option value="Kanchipuram">Kanchipuram</option>
              <option value="Kanyakumari">Kanyakumari</option>
              <option value="Karur">Karur</option>
              <option value="Krishnagiri">Krishnagiri</option>
              <option value="Madurai">Madurai</option>
              <option value="Mayiladuthurai">Mayiladuthurai</option>
              <option value="Nagapattinam">Nagapattinam</option>
              <option value="Namakkal">Namakkal</option>
              <option value="Nilgiris">Nilgiris</option>
              <option value="Perambalur">Perambalur</option>
              <option value="Pudukkottai">Pudukkottai</option>
              <option value="Ramanathapuram">Ramanathapuram</option>
              <option value="Ranipet">Ranipet</option>
              <option value="Salem">Salem</option>
              <option value="Sivaganga">Sivaganga</option>
              <option value="Tenkasi">Tenkasi</option>
              <option value="Thanjavur">Thanjavur</option>
              <option value="Theni">Theni</option>
              <option value="Thoothukudi">Thoothukudi</option>
              <option value="Tiruchirappalli">Tiruchirappalli</option>
              <option value="Tirunelveli">Tirunelveli</option>
              <option value="Tirupathur">Tirupathur</option>
              <option value="Tiruppur">Tiruppur</option>
              <option value="Tiruvallur">Tiruvallur</option>
              <option value="Tiruvannamalai">Tiruvannamalai</option>
              <option value="Tiruvarur">Tiruvarur</option>
              <option value="Vellore">Vellore</option>
              <option value="Viluppuram">Viluppuram</option>
              <option value="Virudhunagar">Virudhunagar</option>
            </select>
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Email Id</p>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="Enter your Mail Id"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Phone Number</p>
            <input
              type="tel"
              name="phone"
              value={formData.phone}
              onChange={handleChange}
              placeholder="Enter your Number"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Password</p>
            <input
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              placeholder="Enter your Password"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Password Re-confirmation</p>
            <input
              type="password"
              name="confirmPassword"
              value={formData.confirmPassword}
              onChange={handleChange}
              placeholder="Reconfirm your Password"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Aadhar Number</p>
            <input
              type="text"
              name="aadharNumber"
              value={formData.aadharNumber}
              onChange={handleChange}
              placeholder="Enter your Aadhar Number"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Bar Council Number</p>
            <input
              type="text"
              name="barCouncilNumber"
              value={formData.barCouncilNumber}
              onChange={handleChange}
              placeholder="Enter your Bar Council Number"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Case Preferences</p>
            <input
              type="text"
              name="casePreferences"
              value={formData.casePreferences}
              onChange={handleChange}
              placeholder="Preferred Cases"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '14px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '5px',
              fontSize: '14px',
              fontWeight: 500
            }}>Description</p>
            <input
              type="text"
              name="description"
              value={formData.description}
              onChange={handleChange}
              placeholder="Description"
              required
              style={{
                width: '310px',
                height: '28px',
                marginLeft: '45px',
                borderRadius: '5px',
                border: 'none',
                paddingLeft: '8px',
                fontFamily: '"home-cred", serif',
                fontSize: '14px',
                outline: 'none',
                boxSizing: 'border-box'
              }}
            />
          </div>

          <div style={{ marginBottom: '20px' }}>
            <p style={{
              fontFamily: '"home-para", Cinzel, serif',
              color: 'white',
              marginLeft: '45px',
              marginBottom: '8px',
              fontSize: '14px',
              fontWeight: 500
            }}>Upload your Display Picture</p>
            <input
              type="file"
              name="profilePic"
              accept="image/*"
              onChange={handleChange}
              style={{
                fontFamily: '"home-para", Cinzel, serif',
                color: 'white',
                marginLeft: '45px',
                fontSize: '12px'
              }}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            style={{
              height: '42px',
              width: '210px',
              borderRadius: '21px',
              border: 'none',
              fontFamily: '"home-para", Cinzel, serif',
              fontSize: '16px',
              fontWeight: 600,
              backgroundImage: 'linear-gradient(to bottom right, #966125, #5a4102)',
              color: 'white',
              boxShadow: '0px 0px 5px rgba(0, 0, 0, 0.584)',
              cursor: loading ? 'not-allowed' : 'pointer',
              alignSelf: 'center',
              marginTop: '10px',
              transition: 'all 0.3s'
            }}
            onMouseEnter={(e) => !loading && (e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #c78334, #7c5a04)')}
            onMouseLeave={(e) => !loading && (e.currentTarget.style.backgroundImage = 'linear-gradient(to bottom right, #966125, #5a4102)')}
          >
            {loading ? 'Submitting...' : 'Submit'}
          </button>
        </form>
      </div>

      <div style={{ marginTop: '20px', textAlign: 'center' }}>
        <p style={{ fontFamily: '"home-para", Cinzel, serif', fontSize: '15px', color: '#555' }}>
          Click here to move back to{' '}
          <Link to="/" style={{ color: '#8f6703', fontWeight: 'bold' }}>
            Home
          </Link>
        </p>
      </div>
    </div>
  );
};

export default AdvocateRegisterPage;
