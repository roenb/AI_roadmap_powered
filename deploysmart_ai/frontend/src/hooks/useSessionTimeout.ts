import { useEffect } from "react";
import { jwtDecode } from "jwt-decode";
import { useJourney } from "../components/context/JourneyContext";
import { useUserProfile } from "../components/context/UserProfileContext";

interface TokenPayload {
  exp: number;
  user_id?: string;
}

export const useSessionTimeout = () => {
  const { setCurrentStage } = useJourney();
  const { clearProfile } = useUserProfile();

  useEffect(() => {
    const token = localStorage.getItem("iaiso_auth_token");
    if (!token) return;

    try {
      const decoded = jwtDecode<TokenPayload>(token);
      const currentTime = Date.now() / 1000;

      if (decoded.exp < currentTime) {
        // Session expired
        clearProfile();
        setCurrentStage("LANDING");
        localStorage.removeItem("iaiso_auth_token");
      } else {
        // Set a timer for the remainder of the session
        const timeout = (decoded.exp - currentTime) * 1000;
        const timer = setTimeout(() => {
          clearProfile();
          setCurrentStage("LANDING");
          alert("Your neural session has expired. Please re-authenticate.");
        }, timeout);

        return () => clearTimeout(timer);
      }
    } catch (error) {
      console.error("Failed to decode session token:", error);
      // If token is invalid, clear it to be safe
      localStorage.removeItem("iaiso_auth_token");
    }
  }, [setCurrentStage, clearProfile]);
};