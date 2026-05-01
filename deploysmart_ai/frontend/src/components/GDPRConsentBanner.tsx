import React, { useState, useEffect } from 'react';
import { 
  Box, Button, Text, HStack, VStack, SlideFade, Portal, Switch, 
  FormControl, FormLabel, Icon
} from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';
import { FaShieldAlt } from 'react-icons/fa';

const GDPRConsentBanner = () => {
  const { t } = useTranslation('common');
  const [show, setShow] = useState(false);
  const [doNotSell, setDoNotSell] = useState(false);

  useEffect(() => {
    // DEBUG: Check if code runs
    console.log("GDPR: Component Mounted");

    if (typeof window === 'undefined') return;
    
    // NUCLEAR KEY CHANGE: 'deploysmart_ai_consent_v3' forces a reset for everyone
    const consent = localStorage.getItem('deploysmart_ai_consent_v3');
    
    console.log("GDPR: Current Storage Value:", consent);

    if (!consent) {
      console.log("GDPR: No consent found. Scheduling banner...");
      // Small delay to let page animations settle, then FORCE SHOW
      const timer = setTimeout(() => {
        console.log("GDPR: Showing Banner NOW");
        setShow(true);
      }, 1000);
      return () => clearTimeout(timer);
    } else {
        console.log("GDPR: Consent already present. Hidden.");
    }
  }, []);

  const save = (analytics: boolean, marketing: boolean, dns: boolean) => {
    console.log("GDPR: Saving Consent...");
    if (typeof window !== 'undefined') {
      localStorage.setItem('deploysmart_ai_consent_v3', JSON.stringify({ 
        analytics, 
        marketing, 
        doNotSell: dns, 
        timestamp: Date.now(),
        locale: navigator.language 
      }));
    }
    setShow(false);
  };

  // REMOVED: "if (!ready) return null;" 
  // This ensures the banner renders even if language files are lagging.
  if (!show) return null;

  return (
    <Portal>
      {/* LOCAL PULSE STYLE */}
      <style>{`
        @keyframes borderPulse {
          0% { border-color: rgba(0, 243, 255, 0.3); box-shadow: 0 0 0 0 rgba(0, 243, 255, 0.2); }
          50% { border-color: rgba(0, 243, 255, 0.8); box-shadow: 0 0 20px 0 rgba(0, 243, 255, 0.2); }
          100% { border-color: rgba(0, 243, 255, 0.3); box-shadow: 0 0 0 0 rgba(0, 243, 255, 0.2); }
        }
      `}</style>

      <SlideFade in={show} offsetY="20px">
        <Box 
          position='fixed' 
          bottom={{ base: '4', md: '8' }} 
          left={{ base: '4', md: 'auto' }} 
          right={{ base: '4', md: '8' }} 
          maxW='450px' 
          w="full"
          className='vos-glass' 
          p={6} 
          zIndex={99999} // Max Z-Index to ensure it's on top of everything
          bg="rgba(5, 8, 16, 0.95)"
          backdropFilter="blur(16px)"
          borderRadius="xl"
          border="1px solid"
          borderColor="cyan.500"
          animation="borderPulse 4s infinite"
          boxShadow="0 0 30px rgba(0,0,0,0.8)"
        >
          <VStack spacing={4} align='stretch'>
            
            {/* Header */}
            <HStack justify="space-between">
              <HStack>
                <Icon as={FaShieldAlt} color="cyan.400" />
                <Text fontWeight="bold" fontSize="md" color="white" letterSpacing="wide">
                  {t('gdpr.title', 'SYSTEM PROTOCOL: PRIVACY')}
                </Text>
              </HStack>
            </HStack>

            {/* Description */}
            <Text fontSize='sm' color='gray.400' lineHeight="tall">
              {t('gdpr.description', 'We use cookies to maintain simulation coherence and track entropy variables.')}
            </Text>

            {/* Do Not Sell Switch */}
            <FormControl display='flex' alignItems='center' justifyContent="space-between" bg="whiteAlpha.50" p={2} borderRadius="md">
              <FormLabel htmlFor='dns-switch' mb='0' fontSize="xs" color="cyan.300" cursor="pointer">
                {t('gdpr.do_not_sell', 'Do Not Sell My Data (CCPA)')}
              </FormLabel>
              <Switch 
                id='dns-switch' 
                colorScheme="cyan" 
                size="sm" 
                isChecked={doNotSell}
                onChange={(e) => setDoNotSell(e.target.checked)}
              />
            </FormControl>

            {/* Buttons */}
            <HStack spacing={3} pt={2}>
              <Button 
                variant='outline' 
                colorScheme="gray" 
                size='sm' 
                w="full"
                onClick={() => save(false, false, true)}
                _hover={{ bg: "whiteAlpha.100" }}
              >
                {t('gdpr.reject', 'Reject')}
              </Button>
              <Button 
                variant='solid' 
                bg="cyan.600" 
                color="white"
                size='sm' 
                w="full"
                onClick={() => save(true, true, doNotSell)}
                _hover={{ bg: "cyan.500", boxShadow: "0 0 15px cyan" }}
              >
                {t('gdpr.accept', 'Initialize')}
              </Button>
            </HStack>

          </VStack>
        </Box>
      </SlideFade>
    </Portal>
  );
};

export default GDPRConsentBanner;