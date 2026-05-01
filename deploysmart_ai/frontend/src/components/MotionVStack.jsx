import React from "react";
import { VStack, Box, Heading } from "@chakra-ui/react";
import { motion } from "framer-motion";
import { keyframes } from "@emotion/react";

const chromaticWave = keyframes`
  0% { background-position: -200% center; opacity: 0; }
  100% { background-position: 0% center; opacity: 1; }
`;

const MotionVStack = motion.create(VStack);

export const ForecastSection = ({ sectionId, title, children, isHighlighted = true }) => {
  return (
    <Box id={`section-${sectionId}`} py={20} px={{ base: 4, md: 12 }} w="full" display="flex" justifyContent="center">
      <Box
        maxW="1100px" w="full" p={{ base: 10, md: 20 }} borderRadius="4xl"
        bg="rgba(2, 6, 23, 0.75)" backdropFilter="blur(30px)"
        border="2px solid"
        borderColor={isHighlighted ? "#FF5A5F" : "whiteAlpha.200"}
        boxShadow={isHighlighted ? "0 0 40px rgba(255, 90, 95, 0.2)" : "none"}
        opacity={isHighlighted ? 1 : 0.3}
        transition="all 0.6s ease-in-out"
      >
        <VStack align="start" spacing={8}>
          {title && (
            <Heading
              size="2xl" fontWeight="900" letterSpacing="tighter"
              background="linear-gradient(to-br, #4A90E2 0%, #FF5A5F 50%, #ffffff 100%)"
              backgroundSize="300% auto" bgClip="text"
              animation={`${chromaticWave} 2.5s ease-out forwards`}
            >
              {title}
            </Heading>
          )}
          <MotionVStack spacing={8} align="start" w="full">
            {children}
          </MotionVStack>
        </VStack>
      </Box>
    </Box>
  );
};