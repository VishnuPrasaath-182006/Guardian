import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

// Storage helpers
export const getStoredUser = () => {
  try {
    const user = localStorage.getItem('guardian_user');
    return user ? JSON.parse(user) : null;
  } catch (e) {
    return null;
  }
};

export const setStoredUser = (user) => {
  localStorage.setItem('guardian_user', JSON.stringify(user));
};

export const clearStoredUser = () => {
  localStorage.removeItem('guardian_user');
};

// Connection tracking helpers
export const getConnectedPairs = () => {
  try {
    return JSON.parse(localStorage.getItem('guardian_connected_pairs') || '[]');
  } catch (e) {
    return [];
  }
};

export const isPairConnected = (myId, peerId) => {
  if (!myId || !peerId) return false;
  const a = String(myId).toLowerCase().trim();
  const b = String(peerId).toLowerCase().trim();
  const pairKey = a < b ? `${a}__${b}` : `${b}__${a}`;
  const pairs = getConnectedPairs();
  return pairs.includes(pairKey);
};

export const setPairConnected = (myId, peerId) => {
  if (!myId || !peerId) return;
  const a = String(myId).toLowerCase().trim();
  const b = String(peerId).toLowerCase().trim();
  const pairKey = a < b ? `${a}__${b}` : `${b}__${a}`;
  const pairs = getConnectedPairs();
  if (!pairs.includes(pairKey)) {
    pairs.push(pairKey);
    localStorage.setItem('guardian_connected_pairs', JSON.stringify(pairs));
  }
};

// Profile connection notification helpers
export const getConnectionNotifications = (userId) => {
  try {
    const all = JSON.parse(localStorage.getItem('guardian_connection_notifications') || '[]');
    const key = String(userId).toLowerCase().trim();
    return all.filter(n => String(n.recipientId).toLowerCase().trim() === key);
  } catch (e) {
    return [];
  }
};

export const addConnectionNotification = ({ recipientId, senderId, senderName, senderRole, senderAvatar }) => {
  try {
    const all = JSON.parse(localStorage.getItem('guardian_connection_notifications') || '[]');
    const recKey = String(recipientId).toLowerCase().trim();
    const sendKey = String(senderId).toLowerCase().trim();
    
    // Check if unread notification already exists
    const exists = all.find(n => String(n.recipientId).toLowerCase().trim() === recKey && String(n.senderId).toLowerCase().trim() === sendKey && !n.read);
    if (!exists) {
      all.unshift({
        id: 'notif_' + Date.now() + '_' + Math.floor(Math.random() * 1000),
        recipientId: recipientId,
        senderId: senderId,
        senderName: senderName,
        senderRole: senderRole || 'User',
        senderAvatar: senderAvatar || '/download.jpg',
        timestamp: new Date().toISOString(),
        read: false
      });
      localStorage.setItem('guardian_connection_notifications', JSON.stringify(all));
      window.dispatchEvent(new Event('guardian_notifications_updated'));
    }
  } catch (e) {
    console.error('Error saving connection notification:', e);
  }
};

export const markConnectionNotificationRead = (notifId) => {
  try {
    const all = JSON.parse(localStorage.getItem('guardian_connection_notifications') || '[]');
    const updated = all.map(n => n.id === notifId ? { ...n, read: true } : n);
    localStorage.setItem('guardian_connection_notifications', JSON.stringify(updated));
    window.dispatchEvent(new Event('guardian_notifications_updated'));
  } catch (e) {}
};

export const clearAllConnectionNotifications = (userId) => {
  try {
    const all = JSON.parse(localStorage.getItem('guardian_connection_notifications') || '[]');
    const key = String(userId).toLowerCase().trim();
    const updated = all.map(n => String(n.recipientId).toLowerCase().trim() === key ? { ...n, read: true } : n);
    localStorage.setItem('guardian_connection_notifications', JSON.stringify(updated));
    window.dispatchEvent(new Event('guardian_notifications_updated'));
  } catch (e) {}
};

export const hasUnreadConnectionNotifications = (userId) => {
  if (!userId) return false;
  const notifs = getConnectionNotifications(userId);
  return notifs.some(n => !n.read);
};

// Initial Mock data
export const INITIAL_ADVOCATES = [
  {
    id: 1,
    entity_id: "advocate_udhayakumar",
    name: "Udhayakumar",
    role: "Advocate",
    image: "/download.jpg",
    region: "Madurai",
    experience: "15 years",
    categories: ["Civil"],
    court: "Madurai District & Sessions Court",
    specializations: ["Civil Law", "Family Disputes", "Land Tenancy", "Labor Law"],
    cases: "Family Law, Land Tenancy & Labor Law",
    rating: 4.9,
    reviewsCount: 48,
    description: "Senior practitioner in district courts handling civil mediation, property settlements, matrimonial disputes, and labor grievance redressal."
  },
  {
    id: 2,
    entity_id: "advocate_vishnu_prasaath",
    name: "Vishnu prasaath S",
    role: "Advocate",
    image: "/download.jpg",
    region: "Coimbatore",
    experience: "8 years",
    categories: ["Criminal"],
    court: "Coimbatore District & Sessions Court",
    specializations: ["Criminal Defense", "Cyber Crime", "Constitutional Law", "Bail Petitions"],
    cases: "Criminal Defense, Cyber Crime & Constitutional Law",
    rating: 4.9,
    reviewsCount: 62,
    description: "Dedicated to protecting citizens' rights and constitutional safeguards with a specialized practice in cyber legal advisory, trial court defense, and bail proceedings."
  },
  {
    id: 3,
    entity_id: "advocate_sriraam",
    name: "Sriraam",
    role: "Advocate",
    image: "/download.jpg",
    region: "Salem",
    experience: "10 years",
    categories: ["Civil"],
    court: "Salem District Court & Consumer Forum",
    specializations: ["Civil Litigation", "Consumer Protection", "Banking Recovery", "Arbitration"],
    cases: "Consumer Protection, Banking & Arbitration",
    rating: 4.8,
    reviewsCount: 39,
    description: "Specialized in consumer court litigations, banking recovery regulations, commercial arbitration, and contractual enforcement."
  },
  {
    id: 4,
    entity_id: "advocate_sethumadhavan",
    name: "Sethumadhavan",
    role: "Advocate",
    image: "/download.jpg",
    region: "Chennai",
    experience: "12 years",
    categories: ["Civil", "Criminal"],
    court: "Madras High Court & City Civil Court",
    specializations: ["Civil Property Litigation", "Criminal Defense", "Corporate Law", "High Court Appeals"],
    cases: "Property, Civil & Corporate Criminal Defense",
    rating: 5.0,
    reviewsCount: 74,
    description: "Specializing in High Court civil disputes, property partition suits, corporate legal consultation, and complex criminal defense."
  }
];

export const INITIAL_VICTIMS = [
  {
    id: 1,
    entity_id: "user_udhayakumar",
    name: "Udhayakumar",
    role: "Victim",
    image: "/download.jpg",
    region: "Madurai",
    category: "Employment",
    categories: ["Employment", "Labor Law"],
    caseTitle: "Unlawful Employment Termination",
    costPreference: "Rs. 30,000",
    description: "Terminated without statutory notice period or severance package after 4 years of continuous service."
  },
  {
    id: 2,
    entity_id: "user_vishnu_prasaath",
    name: "Vishnu prasaath S",
    role: "User",
    image: "/download.jpg",
    region: "Coimbatore",
    category: "Consumer",
    categories: ["Consumer", "Fraud"],
    caseTitle: "Consumer Product Fraud & Recovery",
    costPreference: "Rs. 15,000",
    description: "E-commerce platform delivered non-functional equipment and rejected refund request. Seeking legal notice filing."
  },
  {
    id: 3,
    entity_id: "user_sriraam",
    name: "Sriraam",
    role: "Victim",
    image: "/download.jpg",
    region: "Salem",
    category: "Property",
    categories: ["Property", "Tenancy"],
    caseTitle: "Tenancy Deposit Retention Dispute",
    costPreference: "Rs. 10,000",
    description: "Landlord withheld security deposit without valid rationale following peaceful handover of residential property."
  },
  {
    id: 4,
    entity_id: "user_sethumadhavan",
    name: "Sethumadhavan",
    role: "Victim",
    image: "/download.jpg",
    region: "Chennai",
    category: "Property",
    categories: ["Property", "Land Dispute"],
    caseTitle: "Property Boundary & Title Dispute",
    costPreference: "Rs. 25,000",
    description: "Seeking assistance regarding ancestral land encroachment in suburban Chennai. Legal documentation verified."
  }
];

export const getCanonicalEntityId = (raw, role = 'User') => {
  if (!raw) return role.toLowerCase() === 'advocate' ? 'advocate_vishnu_prasaath' : 'user_vishnu_prasaath';
  const s = String(raw).toLowerCase().replace(/^adv\.\s*/i, '').replace(/^advocate\s*/i, '').replace(/^client\s*/i, '').replace(/^user\s*/i, '').trim();
  const isAdv = String(role).toLowerCase() === 'advocate' || s.includes('advocate');
  const prefix = isAdv ? 'advocate' : 'user';

  if (s.includes('vishnu') || s.includes('prasaath')) return `${prefix}_vishnu_prasaath`;
  if (s.includes('sriraam') || s.includes('sriram')) return `${prefix}_sriraam`;
  if (s.includes('sethu')) return `${prefix}_sethumadhavan`;
  if (s.includes('udhay')) return `${prefix}_udhayakumar`;
  return `${prefix}_vishnu_prasaath`;
};

export const makeDeterministicConvKey = (id1, id2) => {
  const a = String(id1).toLowerCase().trim();
  const b = String(id2).toLowerCase().trim();
  return `conv_${a < b ? a : b}__${a < b ? b : a}`;
};

// Helper to format clean human-readable name from username or email
export const formatProperName = (raw) => {
  if (!raw) return "Vishnu prasaath S";
  if (raw.includes(' ')) {
    return raw.split(' ').filter(Boolean).map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join(' ');
  }
  let emailPrefix = raw.split('@')[0];
  let clean = emailPrefix.replace(/[0-9_.-]/g, ' ').trim();
  let lower = emailPrefix.toLowerCase();

  if (lower.includes('vishnu') || lower.includes('prasaath')) {
    return "Vishnu prasaath S";
  }
  if (lower.includes('sriraam') || lower.includes('sriram')) {
    return "Sriraam";
  }
  if (lower.includes('sethu')) {
    return "Sethumadhavan";
  }
  if (lower.includes('udhay')) {
    return "Udhayakumar";
  }
  if (clean.length > 0) {
    return clean.split(' ').filter(Boolean).map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join(' ');
  }
  return emailPrefix.charAt(0).toUpperCase() + emailPrefix.slice(1);
};

// Authentication API
export const authService = {
  login: async (email, password, requestedRole = '') => {
    const roleNormalized = requestedRole.toLowerCase() === 'advocate' ? 'Advocate' : (requestedRole.toLowerCase() === 'user' ? 'User' : '');

    try {
      const response = await apiClient.post('/auth/login', { email, password });
      if (response.data) {
        const userObj = {
          ...response.data,
          role: roleNormalized || response.data.role || 'User',
          name: response.data.name || formatProperName(email)
        };
        setStoredUser(userObj);
        return userObj;
      }
    } catch (err) {
      console.warn('Backend login request failed, using local auth session:', err.message);
      
      // Check if user was registered locally
      let registeredUsers = [];
      try {
        registeredUsers = JSON.parse(localStorage.getItem('guardian_registered_users') || '[]');
      } catch (e) {}

      const found = registeredUsers.find(u => u.email.toLowerCase() === email.toLowerCase());
      const userRole = roleNormalized || (found?.role) || (email.toLowerCase().includes('advocate') ? 'Advocate' : 'User');
      const userName = found?.name || formatProperName(email);

      const mockUser = {
        id: found?.id || 101,
        name: userName,
        email: email,
        phone: found?.phone || "+91 9876543210",
        role: userRole,
        region: found?.region || "Coimbatore",
        costPreferences: found?.costPreferences || "50,000",
        is_verified_Advocate: userRole === 'Advocate'
      };
      setStoredUser(mockUser);
      return mockUser;
    }
  },

  register: async (userData) => {
    try {
      const response = await apiClient.post('/auth/register', userData);
      if (response.data) {
        setStoredUser(response.data);
        return response.data;
      }
    } catch (err) {
      console.warn('Backend register request failed, saving to local registry:', err.message);
      const mockUser = {
        id: Math.floor(Math.random() * 1000) + 100,
        name: formatProperName(userData.name || userData.username),
        email: userData.email,
        phone: userData.phone,
        role: userData.role || 'User',
        region: userData.region || 'Chennai',
        costPreferences: userData.costPreferences || "50,000",
        is_verified_Advocate: userData.role === 'Advocate'
      };

      try {
        const registeredUsers = JSON.parse(localStorage.getItem('guardian_registered_users') || '[]');
        registeredUsers.push(mockUser);
        localStorage.setItem('guardian_registered_users', JSON.stringify(registeredUsers));
      } catch (e) {}

      setStoredUser(mockUser);
      return mockUser;
    }
  },

  logout: () => {
    clearStoredUser();
  }
};

// Chatbot AI API (Guardian AI)
export const chatService = {
  sendMessage: async (message, speed = 'Detailed', apiKey = '', history = []) => {
    try {
      const response = await apiClient.post('/api/chat', {
        message,
        speed,
        api_key: apiKey,
        history
      });
      return response.data;
    } catch (err) {
      console.warn('Backend chat API offline, returning intelligent local response:', err.message);
      // Simulate response delay for realistic feel
      await new Promise(res => setTimeout(res, 600));
      return {
        response: generateLegalResponse(message)
      };
    }
  },

  clearHistory: async () => {
    try {
      await apiClient.post('/api/clear_history');
    } catch (e) {
      console.warn('Backend clear history offline:', e.message);
    }
  }
};

// Helper for realistic fallback legal responses
function generateLegalResponse(query) {
  const raw = (query || "").trim().toLowerCase();
  const q = raw.replace(/^[^\w]+|[^\w]+$/g, '');
  
  // Greetings & Well-being
  if (/^(hi|hello|hey|hai|heyy|hii|hiii|greetings|good\s+morning|good\s+evening|namaste|vanakkam|vanakam|howdy|yo|sup)\b/i.test(q) || q === "hi" || q === "hello" || q === "hey" || q === "hai") {
    return "Hello! I am **Guardian**, your AI Legal Assistant specializing in Indian Law. How are you doing today? How can I assist you with your legal questions or scenario?";
  }
  if (/^(how are you|how are you doing|how's it going|what's up|how r u|how are u)\b/i.test(q)) {
    return "I'm doing well, thank you for asking! I'm here and ready to help you navigate Indian law with ease and clarity. What legal question is on your mind today?";
  }
  if (/^(thank\s*(you|u)|thanks|thx|tq|ty|tysm|shukriya|dhanyawad|nandri|great\s*thanks|ok\s*thanks|ok|okay|got\s*it|understood|k|fine)\b/i.test(q) || q === "thank u" || q === "thanks" || q === "tq" || q === "ty" || q === "ok" || q === "okay") {
    return "You're very welcome! If you have any more legal questions, need clarification on a section, or want to explore practical next steps, I'm right here to help.";
  }
  if (/^(bye|goodbye|see you|take care|tata|byee|bye bye)\b/i.test(q)) {
    return "Goodbye! Take care and feel free to reach out whenever you need legal guidance. Have a wonderful day!";
  }
  if (/^(who are you|what can you do|how (can|will) you help|help me|what is your name)\b/i.test(q)) {
    return "I am **Guardian**, an AI Legal Information Assistant specializing in Indian Law. I analyze legal scenarios under current laws (BNS, BNSS, BSA, IT Act, Consumer Protection Act), evaluate key legal elements, verified punishments, and practical procedural steps. How can I help you today?";
  }

  // Non-legal queries
  if (!/(law|legal|section|sec|ipc|crpc|bns|court|police|fir|crime|fraud|scam|property|tenant|landlord|consumer|bail|arrest|complaint|cheque|salary|harassment|trespass|notice)/i.test(q)) {
    return "Haha, while I'd love to chat about other topics, I am **Guardian**, an AI assistant specifically dedicated to Indian Law and legal guidance! I can help you with anything related to legal rights, police procedures, IPC/BNS sections, cyber fraud, property disputes, and consumer issues. How can I assist you with a legal question today?";
  }

  // Cyber Fraud
  if (q.includes('cyber') || q.includes('online') || q.includes('scam') || q.includes('telegram') || q.includes('otp')) {
    return `### Scenario Analysis
The victim was approached online via messaging or phishing platforms, deceived into transferring money or sharing credentials, resulting in unauthorized financial loss.

### Statutory Framework
| Act & Section | Nature & Offence | Triable By / Punishment |
| :--- | :--- | :--- |
| IT Act, 2000 - Section 66C & 66D | Identity Theft & Cheating by Personation | Magistrate / Up to 3 years imprisonment and fine |
| Bharatiya Nyaya Sanhita, 2023 - Section 318(4) | Cheating and dishonestly inducing delivery of property | Cognizable, Non-bailable / Up to 7 years imprisonment and fine |

### Legal Solution & Available Remedies
1. **Real-Time Account Freeze:** Instant freezing of the scammer's bank account via 1930 Helpline.
2. **Bank Fraud Dispute:** Zero-liability compensation claim filed with the home bank within 3 days.
3. **Court Restitution:** Application under Section 503 BNSS for court release of frozen funds.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Call National Cyber Helpline **1930** immediately to freeze recipient accounts.
- **Step 2:** File an official complaint on **cybercrime.gov.in** within 24 hours.
- **Step 3:** Submit a written dispute at your home bank branch with complaint acknowledgement.
- **Step 4:** Compile all transaction receipts, UTRs, and chat logs as evidence under Section 63 BSA.

### Summary & Conclusion
Cyber fraud triggers dual liability under the IT Act and Section 318(4) BNS. Immediate reporting within the golden hour maximizes chances of fund recovery.

---
*Disclaimer: Educational legal information only, not professional legal advice.*`;
  }

  // Tenancy Dispute
  if (q.includes('tenant') || q.includes('landlord') || q.includes('deposit') || q.includes('rent')) {
    return `### Scenario Analysis
A tenant has peacefully vacated rented premises and handed over possession, but the landlord is arbitrarily retaining the security deposit or threatening unlawful eviction without court procedure.

### Statutory Framework
| Act & Section | Legal Nature | Remedies Available |
| :--- | :--- | :--- |
| Transfer of Property Act, 1882 - Section 106 & 108 | Civil Tenancy Dispute / Contractual Breach | Full refund of deposit with 6% to 9% p.a. interest, damages, and litigation costs |
| Model Tenancy Act / State Rent Control Acts | Statutory Tenancy Redressal | Summary recovery before Rent Authority / Rent Tribunal |

### Legal Solution & Available Remedies
1. **Statutory 15-Day Demand Notice:** Formal legal notice demanding refund within 15 days with interest.
2. **Rent Tribunal Application:** Filing before the local Rent Authority for summary recovery.
3. **Consumer Commission Complaint:** Filing for deficiency in housing services under Consumer Protection Act 2019.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Assemble the signed Rental Agreement, rent bank transfer receipts, and handover photos.
- **Step 2:** Serve a formal Demand Notice via Registered Post and Email giving 15 days to pay.
- **Step 3:** File an application before the local **Rent Authority / Rent Tribunal**.
- **Step 4:** If landlord disconnects essential amenities, file an urgent interim restoration petition.

### Summary & Conclusion
Landlords cannot legally withhold security deposits without itemized, documented repair damages. Statutory tribunals provide swift recovery mechanisms.

---
*Disclaimer: Educational legal information only, not professional legal advice.*`;
  }

  // Land Encroachment
  if (q.includes('property') || q.includes('land') || q.includes('encroachment') || q.includes('trespass')) {
    return `### Scenario Analysis
An unauthorized party has entered upon private titled land, altered boundary fences, or attempted illegal physical encroachment over immovable property.

### Statutory Framework
| Act & Section | Classification | Punishment / Relief |
| :--- | :--- | :--- |
| Bharatiya Nyaya Sanhita, 2023 - Section 329 | Cognizable, Bailable, Triable by Magistrate | Imprisonment up to 3 months, or fine up to Rs. 5,000, or both |
| Specific Relief Act, 1963 - Section 6 & 38 | Civil Injunction & Recovery of Possession | Civil Restraining Order / Demolition Decree |

### Legal Solution & Available Remedies
1. **Revenue Demarcation:** Official survey and demarcation by Tahsildar / Taluk Surveyor.
2. **Civil Injunction (Stay Order):** Filing under Section 38 Specific Relief Act with Order 39 Rules 1 & 2 CPC for interim stay.
3. **Police Complaint:** Filing under Section 329 BNS for criminal trespass to preserve peace.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Collect registered Sale Deed, updated Patta, Chitta, and FMB survey sketch.
- **Step 2:** Apply for official boundary demarcation before the local Tahsildar / Surveyor.
- **Step 3:** File a police complaint for Criminal Trespass (Section 329 BNS).
- **Step 4:** File a Civil Suit for Permanent Injunction and Interim Restraining Order in Civil Court.

### Summary & Conclusion
Land encroachment is both a civil violation and criminal trespass under Section 329 BNS. Combining revenue survey with a civil injunction provides complete protection.

---
*Disclaimer: Educational legal information only, not professional legal advice.*`;
  }

  // Police Arrest & FIR
  if (q.includes('fir') || q.includes('police') || q.includes('arrest') || q.includes('bail')) {
    return `### Scenario Analysis
The scenario involves police inquiries, threat of warrantless arrest, or refusal by police to register an FIR for a cognizable crime.

### Statutory Framework
| Act & Section | Statutory Mandate | Legal Safeguards |
| :--- | :--- | :--- |
| Bharatiya Nagarik Suraksha Sanhita, 2023 - Section 35(3) | Notice of Appearance | Mandatory notice for offences punishable with imprisonment up to 7 years |
| Bharatiya Nagarik Suraksha Sanhita, 2023 - Section 173 | Registration of Cognizable FIR | Mandatory registration of FIR (Lalita Kumari mandate) |
| Constitution of India - Article 22(1) | Fundamental Right on Arrest | Right to be informed of grounds and consult an advocate |

### Legal Solution & Available Remedies
1. **Notice under Section 35(3) BNSS:** Demand written notice rather than warrantless arrest.
2. **Anticipatory Bail:** Apply under Section 482 BNSS before Sessions Court or High Court.
3. **Magistrate Direction:** File application under Section 175(3) BNSS if police refuse FIR.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Demand written Arrest Memo with date, time, and witness signature.
- **Step 2:** Exercise constitutional right under Article 22(1) to contact family and an advocate immediately.
- **Step 3:** If police refuse FIR, submit a written complaint to Superintendent of Police under Section 173(3) BNSS.
- **Step 4:** Approach the Magistrate under Section 175(3) BNSS for an investigation order.

### Summary & Conclusion
Arrest powers are strictly governed by Section 35 BNSS and constitutional safeguards. Police cannot make arbitrary arrests without compliance with statutory notices.

---
*Disclaimer: Educational legal information only, not professional legal advice.*`;
  }

  // Default Legal Query
  return `### Scenario Analysis
The factual situation described involves rights and liabilities governed by Indian substantive and procedural enactments.

### Statutory Framework
| Act & Section | Jurisdiction / Forum | Procedural Code |
| :--- | :--- | :--- |
| Bharatiya Nyaya Sanhita, 2023 | Jurisdictional Magistrate / Sessions Court | BNSS, 2023 & BSA, 2023 |
| Relevant Special / Civil Enactments | Competent Civil Court / Regulatory Tribunal | Civil Procedure Code, 1908 |

### Legal Solution & Available Remedies
1. **Pre-Litigation Legal Notice:** Issue formal notice granting 15 days for resolution.
2. **Judicial Filing:** File appropriate petition or complaint before the competent Civil/Criminal court or Tribunal.
3. **ADR & Mediation:** Explore mediation before the District Legal Services Authority (DLSA).

### Step-by-Step Actionable Legal Steps
- **Step 1:** Collect and organize all related physical and digital evidence under Section 63 BSA.
- **Step 2:** Have an advocate draft and serve a formal Legal Notice.
- **Step 3:** File a petition before the competent court or administrative authority if unresolved.

### Summary & Conclusion
Careful documentary proof and timely pre-litigation notices are key to resolving legal disputes under Indian law.

---
*Disclaimer: Educational legal information only, not professional legal advice.*`;
}

// Advocates API
export const advocateService = {
  getAll: async () => {
    return INITIAL_ADVOCATES;
  },
  getById: async (id) => {
    const adv = INITIAL_ADVOCATES.find(a => a.id === Number(id));
    return adv || INITIAL_ADVOCATES[0];
  }
};

// Victims / Users API
export const victimService = {
  getAll: async () => {
    return INITIAL_VICTIMS;
  },
  getById: async (id) => {
    const vic = INITIAL_VICTIMS.find(v => v.id === Number(id));
    return vic || INITIAL_VICTIMS[0];
  }
};

// WhatsApp-Style 1-to-1 Direct Messaging & Private File Sharing API
export const directMessageService = {
  connectLawyer: async (userId, userName, userRole, lawyerId, lawyerName, lawyerRole = 'Advocate', lawyerAvatar = '/download.jpg') => {
    try {
      const response = await apiClient.post('/api/direct_messages/connect', {
        user_id: String(userId),
        user_name: userName,
        user_role: userRole,
        lawyer_id: String(lawyerId),
        lawyer_name: lawyerName,
        lawyer_role: lawyerRole,
        lawyer_avatar: lawyerAvatar
      });
      return response.data;
    } catch (e) {
      console.warn('Backend direct message connect fallback:', e.message);
      return null;
    }
  },

  getConversations: async (userId, userName, userRole = 'User') => {
    try {
      const response = await apiClient.get('/api/direct_messages/conversations', {
        params: { user_id: String(userId), user_name: userName, user_role: userRole }
      });
      return response.data?.conversations || [];
    } catch (e) {
      console.warn('Backend conversations fetch fallback:', e.message);
      return [];
    }
  },

  getMessages: async (convKey, requesterId) => {
    try {
      const response = await apiClient.get('/api/direct_messages/messages', {
        params: { conv_key: convKey, requester_id: String(requesterId) }
      });
      return response.data?.messages || [];
    } catch (e) {
      console.warn('Backend message history fetch fallback:', e.message);
      return [];
    }
  },

  sendMessage: async (convKey, senderId, senderName, senderRole, recipientId, recipientName, text) => {
    try {
      const response = await apiClient.post('/api/direct_messages/send', {
        conv_key: convKey,
        sender_id: String(senderId),
        sender_name: senderName,
        sender_role: senderRole,
        recipient_id: String(recipientId),
        recipient_name: recipientName,
        text: text
      });
      return response.data?.message;
    } catch (e) {
      console.warn('Backend send message fallback:', e.message);
      return null;
    }
  },

  uploadFile: async (convKey, senderId, senderName, senderRole, recipientId, recipientName, file, text = '') => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('conv_key', convKey);
      formData.append('sender_id', String(senderId));
      formData.append('sender_name', senderName);
      formData.append('sender_role', senderRole);
      formData.append('recipient_id', String(recipientId));
      formData.append('recipient_name', recipientName);
      if (text) formData.append('text', text);

      const response = await apiClient.post('/api/direct_messages/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      return response.data?.message;
    } catch (e) {
      console.warn('Backend file upload fallback:', e.message);
      return null;
    }
  },

  markAsRead: async (convKey, recipientId) => {
    try {
      const response = await apiClient.post('/api/direct_messages/mark_read', {
        conv_key: convKey,
        recipient_id: String(recipientId)
      });
      return response.data;
    } catch (e) {
      return null;
    }
  }
};

