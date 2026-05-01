import apiClient from "../utils/apiClient";

export const userService = {
  // Aligned with the name expected by forgot-password.js
  requestPasswordReset: async (email) => {
    const response = await apiClient.post("/auth/forgot-password", { email });
    return response.data;
  },
  // Legacy name alias to prevent other breakage
  forgotPassword: async (email) => {
    return userService.requestPasswordReset(email);
  },
  resetPassword: async (token, newPassword) => {
    const response = await apiClient.post("/auth/reset-password", {
      token,
      newPassword,
    });
    return response.data;
  },
};

// Explicitly export named function for Webpack stability
export const requestPasswordReset = userService.requestPasswordReset;
export default userService;
