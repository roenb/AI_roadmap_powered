// deploysmart_ai_web_src/frontend/src/pages/config.js
import React, { useEffect, useState } from "react";
import {
  Box,
  Heading,
  Text,
  VStack,
  Center,
  useColorModeValue,
  Spinner,
} from "@chakra-ui/react";
import { useTranslation } from "react-i18next";
import { useLang } from "../components/context/LangContext";

const ConfigPage = () => {
  const { t, ready } = useTranslation(["config", "translation"]);
  const { lang, setLang, availableLangs, getLabel } = useLang();
  const [isClient, setIsClient] = useState(false);

  // 🔑 FIX 1: Set page background to transparent so VOS Particles show through
  const bgColor = "transparent"; 
  
  // 🔑 FIX 2: Use a "Glassmorphism" effect for the center box. 
  // We reduce the opacity from 0.92 to 0.4 so it looks like a HUD overlay.
  const boxBgColor = useColorModeValue(
    "rgba(10, 10, 47, 0.3)", 
    "rgba(10, 10, 47, 0.4)"
  );
  
  const textColor = useColorModeValue("white", "gray.100");

  useEffect(() => {
    setIsClient(true);
  }, []);

  const handleLanguageChange = (e) => {
    const newLang = e.target.value;
    setLang(newLang);
    // Note: i18n should be imported or accessed via useTranslation if needed
  };

  if (!ready || !isClient) {
    return (
      <Center h="100vh" bg="transparent">
        <Spinner size="xl" color="cyan.500" />
      </Center>
    );
  }

  return (
    <Box 
      minH="100vh" 
      bg={bgColor} // 🔑 Now transparent
      position="relative"
    >
      <Center minH="100vh" px={4}>
        <Box
          bg={boxBgColor} // 🔑 Now semi-transparent glass
          p={{ base: 6, md: 10 }}
          borderRadius="2xl"
          boxShadow="2xl"
          backdropFilter="blur(10px)" // 💡 Adds a high-end "VOS" frosted glass look
          border="1px solid"
          borderColor="whiteAlpha.200"
          maxW="md"
          w="100%"
        >
          <VStack spacing={6}>
            <Heading color={textColor} size="lg" textAlign="center">
              {t("config.title")}
            </Heading>
            <Text color={textColor} textAlign="center">
              {t("config.subtitle")}
            </Text>
            <Box 
              px={3} 
              py={1} 
              bg="brand.electricBlue" 
              borderRadius="md"
            >
              <Text fontSize="xs" fontWeight="bold" color="white">
                {t("status")}: ACTIVE
              </Text>
            </Box>
          </VStack>
        </Box>
      </Center>
    </Box>
  );
};

export default ConfigPage;