import React from 'react';
import { getStoredUser } from '../services/api';
import UserChatPage from './UserChatPage';
import AdvocateChatPage from './AdvocateChatPage';

const DirectMessagesPage = () => {
  const user = getStoredUser();
  const isAdvocate = (user?.role || '').toLowerCase() === 'advocate';

  if (isAdvocate) {
    return <AdvocateChatPage />;
  }
  return <UserChatPage />;
};

export default DirectMessagesPage;
