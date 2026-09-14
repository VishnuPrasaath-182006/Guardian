import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

import HomePage from './pages/HomePage';
import SignInPage from './pages/SignInPage';
import AdvocateRegisterPage from './pages/AdvocateRegisterPage';
import UserRegisterPage from './pages/UserRegisterPage';
import AdvocateListPage from './pages/AdvocateListPage';
import VictimListPage from './pages/VictimListPage';
import AdvocateProfilePage from './pages/AdvocateProfilePage';
import UserProfilePage from './pages/UserProfilePage';
import AIChatPage from './pages/AIChatPage';
import DirectMessagesPage from './pages/DirectMessagesPage';
import UserChatPage from './pages/UserChatPage';
import AdvocateChatPage from './pages/AdvocateChatPage';
import ErrorBoundary from './components/ErrorBoundary';

function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/home" element={<HomePage />} />
          <Route path="/signin" element={<SignInPage />} />
          <Route path="/register/advocate" element={<AdvocateRegisterPage />} />
          <Route path="/register/user" element={<UserRegisterPage />} />
          <Route path="/advocates" element={<AdvocateListPage />} />
          <Route path="/victims" element={<VictimListPage />} />
          <Route path="/profile/advocate" element={<AdvocateProfilePage />} />
          <Route path="/profile/advocate/:id" element={<AdvocateProfilePage />} />
          <Route path="/dashboard/advocate" element={<AdvocateProfilePage />} />
          <Route path="/profile/user" element={<UserProfilePage />} />
          <Route path="/profile/user/:id" element={<UserProfilePage />} />
          <Route path="/dashboard/user" element={<UserProfilePage />} />
          <Route path="/chat" element={<AIChatPage />} />
          <Route path="/messages" element={<DirectMessagesPage />} />
          <Route path="/user/messages" element={<UserChatPage />} />
          <Route path="/advocate/messages" element={<AdvocateChatPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
