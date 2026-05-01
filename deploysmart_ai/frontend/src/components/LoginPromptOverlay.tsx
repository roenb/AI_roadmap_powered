/**
 * Behavioral Nudge Component.
 * Triggers based on scroll depth or engagement to convert anonymous users.
 */
import React, { useState, useEffect } from "react";
import { Box, Text, Button, SlideFade, useDisclosure } from "@chakra-ui/react";
import { FaLinkedin } from "react-icons/fa";

export const LoginPromptOverlay: React.FC = () => {
  const [isVisible, setIsVisible] = useState(false);
  const { onOpen } = useDisclosure();

  useEffect(() => {
    const handleScroll = () => {
      const scrollPercent =
        (window.scrollY /
          (document.documentElement.scrollHeight - window.innerHeight)) *
        100;
      // Nudge user after 60% scroll depth if not already prompted
      if (
        scrollPercent > 60 &&
        !isVisible &&
        !localStorage.getItem("login_nudge_shown")
      ) {
        setIsVisible(true);
        localStorage.setItem("login_nudge_shown", "true");
      }
    };

    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, [isVisible]);

  if (!isVisible) return null;

  return (
    <SlideFade in={isVisible} offsetY="20px">
      <Box
        position="fixed"
        bottom="40px"
        right="40px"
        p={6}
        bg="brand.600"
        color="white"
        borderRadius="xl"
        boxShadow="2xl"
        zIndex={2000}
        maxW="320px"
      >
        <Text fontWeight="bold" mb={2}>
          Unlock Deep Insights
        </Text>
        <Text fontSize="sm" mb={4}>
          You've explored the basics. Sign in with LinkedIn to see your full
          Reskilling Roadmap and Peer Comparisons.
        </Text>
        <Button
          leftIcon={<FaLinkedin />}
          colorScheme="whiteAlpha"
          variant="solid"
          w="full"
          onClick={onOpen}
        >
          Sign In Now
        </Button>
        <Button
          size="xs"
          variant="link"
          mt={3}
          color="whiteAlpha.800"
          onClick={() => setIsVisible(false)}
        >
          Maybe Later
        </Button>
      </Box>
    </SlideFade>
  );
};
