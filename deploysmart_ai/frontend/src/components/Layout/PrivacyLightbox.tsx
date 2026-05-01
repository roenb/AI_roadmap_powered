import React, { useState, useEffect } from 'react';
import { Box, Button, Text, VStack, HStack, Fade } from '@chakra-ui/react';

export const PrivacyLightbox = () => {
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const consent = localStorage.getItem('vos-gdpr-consent');
    if (!consent) setIsVisible(true);
  }, []);

  const accept = () => {
    localStorage.setItem('vos-gdpr-consent', 'true');
    setIsVisible(false);
  };

  if (!isVisible) return null;

  return (
    <Box position="fixed" bottom="20px" left="20px" zIndex={9999}>
      <Fade in={isVisible}>
        <VStack className="vos-glass" p={6} align="start" maxW="400px">
          <Text fontSize="xs" fontWeight="bold">SOVEREIGN DATA INVARIANT</Text>
          <Text fontSize="2xs" opacity={0.8}>
            By continuing into the Boardwalk Engine, you accept our mechanical boundaries for data containment and privacy magnification.
          </Text>
          <HStack w="full" justify="flex-end">
            <Button size="xs" variant="bluePill" onClick={accept}>ENFORCE PRIVACY</Button>
          </HStack>
        </VStack>
      </Fade>
    </Box>
  );
};