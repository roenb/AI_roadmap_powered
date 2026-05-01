import React from 'react';
import { Text, Box, useColorModeValue } from '@chakra-ui/react';
import { motion } from 'framer-motion';

// FIX: Use standard motion() factory instead of .create() for maximum compatibility
const MotionText = motion(Text);
const MotionBox = motion(Box);

type GlitchProps = {
  quote: string;
  author: string;
  delay?: number;
};

export const SocialGlitchQuote = ({ quote, author, delay = 0 }: GlitchProps) => {
  const glowColor = useColorModeValue("rgba(0, 255, 255, 0.5)", "rgba(180, 0, 255, 0.5)");

  return (
    <MotionBox
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.8 }}
      p={6}
      borderRadius="lg"
      bg="rgba(0,0,0,0.2)"
      borderLeft="2px solid"
      borderColor="cyan.400"
      position="relative"
      overflow="hidden"
    >
      <MotionText
        fontSize="lg"
        fontWeight="bold"
        color="white"
        letterSpacing="wide"
        textShadow={`0 0 10px ${glowColor}`}
      >
        &ldquo;{quote}&rdquo;
      </MotionText>
      <Text mt={2} fontSize="sm" color="gray.400" textAlign="right">
        — {author}
      </Text>
    </MotionBox>
  );
};