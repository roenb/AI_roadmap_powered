import React from 'react';
import { 
  Box, Container, Heading, Text, VStack, Button, SimpleGrid, Icon 
} from '@chakra-ui/react';
import { keyframes } from '@emotion/react'; 
import { FaClipboardCheck, FaChartLine, FaArrowRight } from 'react-icons/fa';
import { motion } from 'framer-motion';
import { useRouter } from 'next/router';
import { useTranslation } from 'next-i18next';

const MotionBox = motion(Box);

// ANIMATIONS - Preserved for Mechanical Hull Feedback
const pulseRedKeyframes = keyframes`
  0% { box-shadow: 0 0 0 0 rgba(229, 62, 62, 0.7); border-color: rgba(229, 62, 62, 0.4); }
  70% { box-shadow: 0 0 0 15px rgba(229, 62, 62, 0); border-color: rgba(229, 62, 62, 1); }
  100% { box-shadow: 0 0 0 0 rgba(229, 62, 62, 0); border-color: rgba(229, 62, 62, 0.4); }
`;

const pulseBlueKeyframes = keyframes`
  0% { box-shadow: 0 0 0 0 rgba(74, 144, 226, 0.7); border-color: rgba(74, 144, 226, 0.4); }
  70% { box-shadow: 0 0 0 15px rgba(74, 144, 226, 0); border-color: rgba(74, 144, 226, 1); }
  100% { box-shadow: 0 0 0 0 rgba(74, 144, 226, 0); border-color: rgba(74, 144, 226, 0.4); }
`;

export const HeroSection = () => {
  const { t } = useTranslation('landing');
  const router = useRouter();

  const animationRed = `${pulseRedKeyframes} 2.5s infinite`;
  const animationBlue = `${pulseBlueKeyframes} 2.5s infinite`;

  return (
    <Box position="relative" minH="90vh" display="flex" alignItems="center" overflow="hidden">
      <Container maxW="container.xl" pt={{ base: 32, md: 24 }} pb={24}>
        
        <VStack 
          spacing={{ base: 10, md: 16 }} 
          textAlign="center"
          p={{ base: 6, md: 16 }}
          className="vos-glass"
          /* UNBOUND CONTAINER: Expanded to ensure the font can reach 72px without hitting walls */
          maxW="container.lg" 
          mx="auto"
        >
          
          <VStack spacing={6} maxW="full" w="full">
  <Text variant="caption" color="brand.electricBlue">
    {t('hero.subtitle')}
  </Text>
  
  <Heading 
    as="h1" 
    className="font-burst"
    sx={{
      fontSize: { 
        /* HARD-LOCK: Ensuring Hero title (56px) > WhoWeAre (48px) */
        base: "36px !important", 
        md: "56px !important", 
        lg: "82px !important" 
      },
      lineHeight: "1.1 !important",
      width: "100%",
      textAlign: "center",
      paddingBottom: "12px"
    }}
  >
    {t('hero.title')}
  </Heading>
  
  <Text 
    variant="subtitle" 
    sx={{
      /* TARGET PARITY: Forcing 20px for the description */
      fontSize: { base: "18px !important", md: "20px !important" },
      lineHeight: "1.6",
      color: "whiteAlpha.800"
    }}
    maxW="3xl" 
    px={{ base: 4, md: 0 }}
  >
    {t('hero.description')}
  </Text>
</VStack>

          <SimpleGrid columns={{ base: 1, md: 2 }} spacing={{ base: 8, md: 12 }} w="full">
            <MotionBox 
              whileHover={{ scale: 1.02 }}
              p={{ base: 6, md: 10 }} 
              bg="rgba(20, 0, 10, 0.6)" 
              border="2px solid"
              borderColor="brand.neonPink" 
              borderRadius="2xl"
              textAlign="left"
              position="relative"
              animation={animationRed}
            >
              <VStack align="start" spacing={6}>
                <Icon as={FaClipboardCheck} boxSize={8} color="brand.neonPink" />
                <Box>
                  <Heading size="xl" color="white" mb={3}>{t('hero.red_pill_title')}</Heading>
                  <Text variant="subtitle" color="gray.400">{t('hero.red_pill_desc')}</Text>
                </Box>
                <Button variant="redPill" w="full" onClick={() => router.push('/roadmap/history')}>
                  {t('hero.inventoryButton')}
                </Button>
              </VStack>
            </MotionBox>

            <MotionBox 
              whileHover={{ scale: 1.02 }} 
              p={{ base: 6, md: 10 }} 
              bg="rgba(0, 10, 20, 0.6)" 
              border="2px solid" 
              borderColor="brand.electricBlue" 
              borderRadius="2xl"
              textAlign="left"
              position="relative"
              animation={animationBlue}
              sx={{ animationDelay: "1.25s" }}
            >
              <VStack align="start" spacing={6}>
                <Icon as={FaChartLine} boxSize={8} color="brand.electricBlue" />
                <Box>
                  <Heading size="xl" color="white" mb={3}>{t('hero.blue_pill_title')}</Heading>
                  <Text variant="subtitle" color="gray.400">{t('hero.blue_pill_desc')}</Text>
                </Box>
                <Button variant="bluePill" w="full" onClick={() => router.push('/forecast')}>
                  {t('hero.forecastButton')}
                </Button>
              </VStack>
            </MotionBox>
          </SimpleGrid>
        </VStack>
      </Container>
    </Box>
  );
};