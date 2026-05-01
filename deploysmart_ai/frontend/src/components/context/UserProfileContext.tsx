import React, { createContext, useContext, useState } from 'react';
import axios from 'axios';

const UserProfileContext = createContext<any>(null);

export const UserProfileProvider = ({ children }: any) => {
  const [profile, setProfile] = useState({
    industry: '',
    job: '',
    hasHistory: false,
    data: null,
    riskScore: 0, // Default initialized
    user: null
  });

  const updateIndustry = (ind: string) => setProfile(prev => ({ ...prev, industry: ind }));
  const updateJob = (job: string) => setProfile(prev => ({ ...prev, job: job }));

  const synthesizeAccount = async (historyData: any) => {
    try {
      const identity = {
        email: historyData.email || historyData.contactInfo?.email || `user_${Date.now()}@vos.local`,
        firstName: historyData.firstName || 'Node',
        lastName: historyData.lastName || 'Alpha',
        rawHistory: historyData
      };

      const res = await axios.post(`${process.env.NEXT_PUBLIC_API_URL}/auth/synthesize`, identity);
      
      // CRITICAL: This update flips the 'isInitialState' in index.tsx
      setProfile(prev => ({
        ...prev,
        hasHistory: true,
        data: historyData,
        riskScore: historyData.riskScore || 42, // Neural baseline
        user: res.data.user
      }));
      
      return true;
    } catch (err) {
      console.error("[SYSTEM] Synthesis Failed", err);
      return false;
    }
  };

  return (
    <UserProfileContext.Provider value={{ profile, updateIndustry, updateJob, synthesizeAccount }}>
      {children}
    </UserProfileContext.Provider>
  );
};

export const useUserProfile = () => useContext(UserProfileContext);