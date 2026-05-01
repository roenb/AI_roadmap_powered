import React from "react";
import { Text, useColorModeValue } from "@chakra-ui/react";

/**
 * @component WhiteText
 * @description A utility component to ensure text is white (or a safe off-white for contrast)
 * regardless of the current color mode, primarily for use over dark/branded backgrounds.
 *
 * It defaults to 'whiteAlpha.900' in Dark Mode (or when over a dark background) and
 * gracefully handles Light Mode by using a standard dark gray (though this component
 * is intended for sections with dark background overrides).
 */
const WhiteText = (props) => {
  // Force a light color when dark mode is active (or if the parent BG is dark)
  // Using 'gray.100' or 'whiteAlpha.900' for better readability than pure white
  const lightColor = useColorModeValue("gray.700", "gray.100");

  return <Text color={lightColor} {...props} />;
};

export default WhiteText;
