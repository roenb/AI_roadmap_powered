import DEFAULT_SYSTEM_CONFIG from "../../config/system_config.json";

// Helper to get the root domain for a given auth server type
export const getAuthServerRootDomain = (authServerType) => {
  if (
    authServerType === "cloud" &&
    DEFAULT_SYSTEM_CONFIG.oauthCloud?.auth_url_base
  ) {
    return DEFAULT_SYSTEM_CONFIG.oauthCloud.auth_url_base.replace("/sso", "");
  } else if (
    authServerType === "de" &&
    DEFAULT_SYSTEM_CONFIG.oauthDE?.auth_url_base
  ) {
    return DEFAULT_SYSTEM_CONFIG.oauthDE.auth_url_base.replace("/sso", "");
  } else if (
    authServerType === "local" &&
    DEFAULT_SYSTEM_CONFIG.oauthLocal?.auth_url_base
  ) {
    // FIX: Add local auth server support
    return DEFAULT_SYSTEM_CONFIG.oauthLocal.auth_url_base.replace("/sso", "");
  }
  return ""; // Return empty string if not configured or null
};

// Helper to construct the full avatar URL
export const constructAvatarUrl = (
  userPictureUrl,
  authServerType,
  getDefaultAvatarUrlFn,
) => {
  // Ensure getDefaultAvatarUrlFn is actually a function or provide a hardcoded fallback
  const getSafeDefaultAvatarUrl =
    typeof getDefaultAvatarUrlFn === "function"
      ? getDefaultAvatarUrlFn
      : () => "/icon-192.png"; // Hardcoded default path if not a function

  // If no userPictureUrl, use default immediately
  if (!userPictureUrl) {
    return getSafeDefaultAvatarUrl();
  }

  // If already an absolute URL (e.g., from an external source or full URL from backend)
  if (
    userPictureUrl.startsWith("http://") ||
    userPictureUrl.startsWith("https://")
  ) {
    return userPictureUrl;
  }

  // Get the root domain using our centralized helper
  const rootDomain = getAuthServerRootDomain(authServerType);
  // If rootDomain is empty (meaning authServerType was not valid/configured), fallback to default
  if (!rootDomain) {
    console.warn(
      `Attempted to construct avatar URL with invalid authServerType: ${authServerType}. Falling back to default.`,
    );
    return getSafeDefaultAvatarUrl();
  }

  // Construct relative URL robustly: ensure baseDomain ends with no slash, and path starts with no slash
  const cleanedBase = rootDomain.endsWith("/")
    ? rootDomain.slice(0, -1)
    : rootDomain;
  const cleanedPath = userPictureUrl.startsWith("/")
    ? userPictureUrl.slice(1)
    : userPictureUrl;

  return `${cleanedBase}/${cleanedPath}`;
};
