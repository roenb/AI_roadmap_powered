import React from "react";
import { Box } from "@chakra-ui/react";

/**
 * A simple container component intended to stick a header to the top of the viewport.
 * Exported as a default export to resolve Header.tsx error.
 */
const FixedHeaderPanel = (props) => {
  return (
    <Box
      position="fixed"
      top="0"
      left="0"
      right="0"
      zIndex="banner"
      {...props}
    />
  );
};

export default FixedHeaderPanel;
