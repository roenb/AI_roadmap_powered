// src/hooks/__tests__/useFeatureAccess.test.ts
import { renderHook } from '@testing-library/react-hooks';
import { AuthProvider } from '../../context/AuthContext';
import { useFeatureAccess } from '../useFeatureAccess';

describe('useFeatureAccess', () => {
  // STORY-5007: Test case for fallback to FREE plan when no user
  test('returns default FREE plan access when no user', () => {
    // FIX: Explicitly wrap JSX in parentheses to prevent SyntaxError
    const wrapper = ({ children }) => (
      <AuthProvider>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useFeatureAccess(), { wrapper });

    expect(result.current.plan).toBe('FREE');
    expect(result.current.canUseLLM).toBe(false);
    expect(result.current.isPro).toBe(false);
    expect(result.current.hasCredits).toBe(false);
    expect(result.current.apiRateLimit).toBe(0);
    expect(result.current.remainingCalls).toBe(0);
  });

  // STORY-5007: Test case for fallback to FREE plan if subscription is undefined/missing
  test('falls back to FREE plan if subscription is missing from user object', () => {
    const wrapper = ({ children }) => (
      <AuthProvider value={{
        user: { email: 'test@example.com', /* no subscription field */ },
        // Mocking only necessary parts for the test, full context not required
        // for this specific fallback scenario
        setUser: () => {},
        loading: false,
        logout: () => {},
        refreshUserProfile: async () => {},
        isToolAutomationEnabled: false,
        getDefaultAvatarUrl: () => '/icon-192.png'
      }}>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useFeatureAccess(), { wrapper });
    expect(result.current.plan).toBe('FREE');
    expect(result.current.canUseLLM).toBe(false);
    expect(result.current.isPro).toBe(false);
  });

  // STORY-5008: Test cases for PRO plan access
  test('grants LLM access for PRO plan users', () => {
    const wrapper = ({ children }) => (
      <AuthProvider value={{
        user: {
          subscription: {
            plan_name: 'PRO',
            can_use_feature_llm: true,
          }
        },
        // Mocking only necessary parts for the test
        setUser: () => {},
        loading: false,
        logout: () => {},
        refreshUserProfile: async () => {},
        isToolAutomationEnabled: false,
        getDefaultAvatarUrl: () => '/icon-192.png'
      }}>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useFeatureAccess(), { wrapper });
    expect(result.current.plan).toBe('PRO');
    expect(result.current.canUseLLM).toBe(true);
    expect(result.current.isPro).toBe(true);
  });

  test('grants LLM access for ENTERPRISE plan users', () => {
    const wrapper = ({ children }) => (
      <AuthProvider value={{
        user: {
          subscription: {
            plan_name: 'ENTERPRISE',
            can_use_feature_llm: true,
          }
        },
        // Mocking only necessary parts for the test
        setUser: () => {},
        loading: false,
        logout: () => {},
        refreshUserProfile: async () => {},
        isToolAutomationEnabled: false,
        getDefaultAvatarUrl: () => '/icon-192.png'
      }}>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useFeatureAccess(), { wrapper });
    expect(result.current.plan).toBe('ENTERPRISE');
    expect(result.current.canUseLLM).toBe(true);
    expect(result.current.isPro).toBe(true);
  });

  // STORY-5008: Test case for feature flags being respected
  test('does not grant LLM access if can_use_feature_llm is false on PRO plan', () => {
    const wrapper = ({ children }) => (
      <AuthProvider value={{
        user: {
          subscription: {
            plan_name: 'PRO',
            can_use_feature_llm: false, // Explicitly false
          }
        },
        // Mocking only necessary parts for the test
        setUser: () => {},
        loading: false,
        logout: () => {},
        refreshUserProfile: async () => {},
        isToolAutomationEnabled: false,
        getDefaultAvatarUrl: () => '/icon-192.png'
      }}>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useFeatureAccess(), { wrapper });
    expect(result.current.plan).toBe('PRO');
    expect(result.current.canUseLLM).toBe(false);
    expect(result.current.isPro).toBe(true);
  });
});