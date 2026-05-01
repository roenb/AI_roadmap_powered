import React from "react";
import { Box, useColorModeValue } from "@chakra-ui/react";

/**
 * @component StickyHeaderContainer
 * @description A wrapper component designed to make the header content sticky on scroll.
 * It applies the necessary CSS properties (position: sticky, top: 0, zIndex) and a background
 * to ensure content scrolls beneath it without showing through.
 */
const StickyHeaderContainer = ({ children, height, ...rest }) => {
  // Dynamically set background color to ensure header covers scrolling content
  const headerBg = useColorModeValue("white", "gray.800");
  // Explicitly set text color to ensure readability against the background.
  const textColor = useColorModeValue("gray.700", "gray.100");

  return (
    <Box
      // Aggressively enforce sticky position and top offset using the 'sx' prop
      // This is necessary to override competing styles from parent components (e.g., transform, overflow)
      sx={{
        position: "sticky",
        top: "0",
        zIndex: "1000", // High z-index to ensure visibility above content
        willChange: "transform", // Optimization hint to mitigate ancestor transform issues
      }}
      bg={headerBg} // Background is dark gray in dark mode
      color={textColor} // Foreground color is light gray in dark mode
      height={height}
      {...rest}
    >
      {children}
    </Box>
  );
};

export default StickyHeaderContainer;
