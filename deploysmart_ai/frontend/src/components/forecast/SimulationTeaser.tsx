import React from 'react';
import { Box, Container, Heading, Text, Button, VStack, Icon } from '@chakra-ui/react';
import { FaPlay, FaFingerprint } from 'react-icons/fa';
import { motion } from 'framer-motion';
import { useRouter } from 'next/router';
import { useTranslation, Trans } from 'next-i18next'; // Import Trans and hook

const MotionBox = motion(Box);

export const SimulationTeaser = () => {
  const router = useRouter();
  const { t } = useTranslation('forecast'); // Use 'forecast' namespace

  return (
    <Box py={24} position="relative" overflow="hidden" borderY="1px solid" borderColor="whiteAlpha.100">
      {/* Background Glitch Effect */}
      <MotionBox 
        position="absolute" top="0" left="0" w="full" h="full" bg="cyan.900" opacity={0.05}
        animate={{ opacity: [0.05, 0.08, 0.05] }} transition={{ duration: 4, repeat: Infinity }}
      />
      
      <Container maxW="4xl" position="relative" zIndex={2}>
        <VStack spacing={8} textAlign="center" p={10} borderRadius="2xl" bg="rgba(0,0,0,0.6)" backdropFilter="blur(10px)">
          
          <Icon as={FaFingerprint} w={12} h={12} color="cyan.500" opacity={0.8} />
          
          <VStack spacing={2}>
            <Heading size="xl" color="white" letterSpacing="tight">
                {t('teaser.title', 'Static Models Fail in Dynamic Systems.')}
            </Heading>
            <Heading size="lg" bgGradient="linear(to-r, cyan.400, purple.500)" bgClip="text">
                {t('teaser.subtitle', "Test Your Industry's Breaking Point.")}
            </Heading>
          </VStack>
          
          <Text color="gray.400" fontSize="lg" maxW="2xl" lineHeight="1.8">
            <Trans i18nKey="teaser.description" ns="forecast">
              The deploysmart_ai Framework provides the theory. The <b>Control Simulator</b> provides the proof. 
              We have built a physics engine that subjects your specific organization type to the pressures of AGI emergence.
            </Trans>
          </Text>

          <Button 
            size="lg" 
            colorScheme="cyan" 
            variant="outline" 
            height="64px"
            px={10}
            fontSize="lg"
            letterSpacing="widest"
            borderWidth="2px"
            _hover={{ bg: "cyan.900", boxShadow: "0 0 30px cyan", transform: "translateY(-2px)" }}
            rightIcon={<Icon as={FaPlay} w={3} h={3} />}
            onClick={() => router.push('/simulate-ai-control')}
          >
            {t('teaser.cta', 'ENTER SIMULATION')}
          </Button>
          
          <Text fontSize="xs" color="gray.600" fontFamily="mono">
            {t('teaser.warning', '* Warning: Results are based on current trajectory variables.')}
          </Text>
        </VStack>
      </Container>
    </Box>
  );
};